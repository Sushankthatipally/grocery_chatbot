export type BillStatus = "pending" | "processing" | "done" | "failed";

export type BillItem = {
  id: string;
  hsn?: string | null;
  product_name?: string | null;
  qty?: number | string | null;
  rate?: number | string | null;
  total_value?: number | string | null;
  name: string;
  quantity: number | string | null;
  unit_price: number | string | null;
  total_price: number | string | null;
  category: string | null;
  confidence_score: number | string | null;
};

export type BillSummary = {
  id: string;
  source_file_name: string | null;
  store_name: string | null;
  bill_date: string | null;
  uploaded_at: string;
  status: BillStatus;
  total_amount: number | string | null;
  currency: string;
};

export type BillDetail = BillSummary & {
  raw_text: string | null;
  image_url: string | null;
  processed_at: string | null;
  items: BillItem[];
  gemini_payload?: Record<string, unknown> | unknown[] | null;
  analysis_provider?: string | null;
};

export type UploadBillResponse = {
  message: string;
  bill: BillDetail;
};

export type ChatResponse = {
  answer: string;
};

export type AnalyticsDatum = {
  label: string;
  value: number;
};

export type DashboardInsights = {
  month: string;
  total_spend: number;
  bill_count: number;
  average_bill: number;
  top_store: string | null;
  trend: AnalyticsDatum[];
  category_breakdown: AnalyticsDatum[];
  store_breakdown: AnalyticsDatum[];
  recent_bills: BillSummary[];
};

export type BudgetStatus = "on_track" | "watch" | "over" | "unset";

export type BudgetCategoryRow = {
  category: string;
  spent: number;
  budget: number;
  remaining: number;
  utilization: number;
  status: BudgetStatus;
};

export type BudgetAlert = {
  id: string;
  title: string;
  message: string;
  severity: "info" | "warning" | "critical";
  category: string | null;
  related_bill_id: string | null;
};

export type BudgetOverview = {
  month: string;
  total_budget: number;
  spent: number;
  remaining: number;
  utilization: number;
  status: BudgetStatus;
  categories: BudgetCategoryRow[];
  alerts: BudgetAlert[];
};

export type BudgetCategoryInput = {
  category: string;
  limit_amount: number;
};

export type BudgetUpdatePayload = {
  total_budget: number | null;
  category_budgets: BudgetCategoryInput[];
};

export type RecommendationItem = {
  name: string;
  store: string;
  quantity: number;
  unit_price: number;
  total_price: number;
  bill_id: string;
  category: string | null;
};

export type RecommendationCard = {
  id: string;
  title: string;
  summary: string;
  reason: string;
  confidence: number;
  estimated_savings: number;
  related_bill_ids: string[];
  items: RecommendationItem[];
  cta_prompt: string;
};

export type RecommendationResponse = {
  month: string;
  recommendations: RecommendationCard[];
};
