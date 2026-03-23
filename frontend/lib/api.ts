import type {
  BillDetail,
  BillSummary,
  BudgetCategoryRow,
  BudgetOverview,
  BudgetUpdatePayload,
  ChatResponse,
  DashboardInsights,
  RecommendationCard,
  RecommendationItem,
  RecommendationResponse,
  UploadBillResponse
} from "@/lib/types";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1").replace(
  /\/$/,
  ""
);

class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type AnalyticsApiResponse = {
  month: string;
  total_spend: number;
  bill_count: number;
  average_bill: number;
  recent_bills: BillSummary[];
  trend: Array<{ date: string; spend: number }>;
  category_breakdown: Array<{ name: string; amount: number }>;
  store_breakdown: Array<{ name: string; amount: number }>;
};

type BudgetApiResponse = {
  month: string;
  total_budget: number | null;
  total_spent: number;
  total_remaining: number | null;
  usage_ratio: number | null;
  status: "not_set" | "healthy" | "warning" | "exceeded";
  category_budgets: Array<{
    category: string;
    budget: number;
    spent: number;
    remaining: number;
    usage_ratio: number;
    status: "healthy" | "warning" | "exceeded" | "unset";
  }>;
  alerts: Array<{
    id: string;
    scope: "total" | "category";
    category: string | null;
    severity: "warning" | "exceeded";
    message: string;
    current_spend: number;
    budget: number;
    related_bill_ids: string[];
  }>;
};

type RecommendationApiResponse = {
  month: string | null;
  items: Array<{
    item_name: string;
    normalized_name: string;
    suggested_quantity: number;
    recommended_store: string;
    best_unit_price: number;
    estimated_total_price: number;
    recent_average_price: number | null;
    estimated_savings: number;
    confidence: number;
    purchase_count: number;
    supporting_store_count: number;
    last_seen: string | null;
    reason: string;
  }>;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store"
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}.`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) {
        detail = payload.detail;
      }
    } catch {
      // Keep the fallback message when the response body is not JSON.
    }
    throw new ApiError(detail, response.status);
  }

  return (await response.json()) as T;
}

export async function listBills(): Promise<BillSummary[]> {
  return request<BillSummary[]>("/bills");
}

export async function getBill(id: string): Promise<BillDetail | null> {
  try {
    return await request<BillDetail>(`/bills/${id}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return null;
    }
    throw error;
  }
}

export async function loadBillDetails(bills: BillSummary[]): Promise<BillDetail[]> {
  const details = await Promise.all(bills.map(async (bill) => getBill(bill.id)));
  return details.filter((bill): bill is BillDetail => Boolean(bill));
}

export async function getAnalyticsOverview(month?: string): Promise<DashboardInsights | null> {
  const query = month ? `?month=${encodeURIComponent(month)}` : "";
  try {
    const response = await request<AnalyticsApiResponse>(`/analytics/overview${query}`);
    return {
      month: response.month,
      total_spend: response.total_spend,
      bill_count: response.bill_count,
      average_bill: response.average_bill,
      top_store: response.store_breakdown[0]?.name || null,
      trend: response.trend.map((entry) => ({
        label: String(entry.date).slice(5),
        value: entry.spend
      })),
      category_breakdown: response.category_breakdown.map((entry) => ({
        label: entry.name,
        value: entry.amount
      })),
      store_breakdown: response.store_breakdown.map((entry) => ({
        label: entry.name,
        value: entry.amount
      })),
      recent_bills: response.recent_bills
    };
  } catch {
    return null;
  }
}

export async function getBudgetOverview(month?: string): Promise<BudgetOverview | null> {
  const query = month ? `?month=${encodeURIComponent(month)}` : "";
  try {
    const response = await request<BudgetApiResponse>(`/budgets${query}`);
    return mapBudgetOverview(response);
  } catch {
    return null;
  }
}

export async function updateBudget(
  month: string,
  payload: BudgetUpdatePayload
): Promise<BudgetOverview> {
  const response = await request<BudgetApiResponse>(`/budgets/${encodeURIComponent(month)}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
  return mapBudgetOverview(response);
}

export async function getRecommendations(month?: string): Promise<RecommendationResponse | null> {
  const query = month ? `?month=${encodeURIComponent(month)}` : "";
  try {
    const response = await request<RecommendationApiResponse>(`/recommendations${query}`);
    return {
      month: response.month || month || new Date().toISOString().slice(0, 7),
      recommendations: response.items.map(mapRecommendationCard)
    };
  } catch {
    return null;
  }
}

export async function uploadBill(file: File): Promise<UploadBillResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return request<UploadBillResponse>("/bills/upload", {
    method: "POST",
    body: formData
  });
}

export async function askChat(message: string): Promise<ChatResponse> {
  return request<ChatResponse>("/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ message })
  });
}

function mapBudgetOverview(response: BudgetApiResponse): BudgetOverview {
  return {
    month: response.month,
    total_budget: response.total_budget ?? 0,
    spent: response.total_spent,
    remaining: response.total_remaining ?? 0,
    utilization: response.usage_ratio !== null ? response.usage_ratio / 100 : 0,
    status: mapBudgetStatus(response.status),
    categories: response.category_budgets.map(mapBudgetCategoryRow),
    alerts: response.alerts.map((alert) => ({
      id: alert.id,
      title: alert.category ? `${alert.category} budget alert` : "Monthly budget alert",
      message: alert.message,
      severity: alert.severity === "exceeded" ? "critical" : "warning",
      category: alert.category,
      related_bill_id: alert.related_bill_ids[0] || null
    }))
  };
}

function mapBudgetCategoryRow(entry: BudgetApiResponse["category_budgets"][number]): BudgetCategoryRow {
  return {
    category: entry.category,
    spent: entry.spent,
    budget: entry.budget,
    remaining: entry.remaining,
    utilization: entry.usage_ratio / 100,
    status: mapBudgetStatus(entry.status)
  };
}

function mapBudgetStatus(
  status: BudgetApiResponse["status"] | BudgetApiResponse["category_budgets"][number]["status"]
) {
  switch (status) {
    case "healthy":
      return "on_track";
    case "warning":
      return "watch";
    case "exceeded":
      return "over";
    case "unset":
      return "unset";
    case "not_set":
      return "unset";
    default:
      return "on_track";
  }
}

function mapRecommendationCard(item: RecommendationApiResponse["items"][number]): RecommendationCard {
  const recommendationItem: RecommendationItem = {
    name: item.item_name,
    store: item.recommended_store,
    quantity: item.suggested_quantity,
    unit_price: item.best_unit_price,
    total_price: item.estimated_total_price,
    bill_id: "",
    category: null
  };

  return {
    id: `rec-${item.normalized_name}`,
    title: `Buy ${item.item_name} from ${item.recommended_store}`,
    summary: `${item.recommended_store} has the best observed price for ${item.item_name}.`,
    reason: item.reason,
    confidence: item.confidence,
    estimated_savings: item.estimated_savings,
    related_bill_ids: [],
    items: [recommendationItem],
    cta_prompt: `Where should I buy ${item.item_name} based on my receipt history?`
  };
}
