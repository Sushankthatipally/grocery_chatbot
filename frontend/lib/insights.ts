import type {
  BillDetail,
  BillSummary,
  BudgetAlert,
  BudgetCategoryRow,
  BudgetOverview,
  DashboardInsights,
  RecommendationCard,
  RecommendationItem,
  RecommendationResponse
} from "@/lib/types";

const DEFAULT_MONTHLY_BUDGET_FACTOR = 1.15;

function toNumber(value: number | string | null | undefined): number {
  if (value === null || value === undefined) {
    return 0;
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : 0;
  }
  const parsed = Number.parseFloat(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function normalizeText(value: string | null | undefined): string {
  return (value ?? "").trim().toLowerCase().replace(/\s+/g, " ");
}

function getEffectiveDate(bill: BillSummary | BillDetail): string {
  return bill.bill_date || bill.uploaded_at.slice(0, 10);
}

function getMonthKey(bill: BillSummary | BillDetail): string {
  return getEffectiveDate(bill).slice(0, 7);
}

function getItemName(item: BillDetail["items"][number]): string {
  return (item.product_name || item.name || "Unknown item").trim();
}

function getItemCategory(item: BillDetail["items"][number]): string {
  return item.category || "Uncategorized";
}

function getItemQuantity(item: BillDetail["items"][number]): number {
  return toNumber(item.qty ?? item.quantity ?? 1) || 1;
}

function getItemUnitPrice(item: BillDetail["items"][number]): number {
  const unitPrice = toNumber(item.rate ?? item.unit_price);
  if (unitPrice > 0) {
    return unitPrice;
  }
  const total = toNumber(item.total_value ?? item.total_price);
  const qty = getItemQuantity(item);
  return qty > 0 ? total / qty : total;
}

function getItemTotalPrice(item: BillDetail["items"][number]): number {
  const total = toNumber(item.total_value ?? item.total_price);
  if (total > 0) {
    return total;
  }
  return getItemQuantity(item) * getItemUnitPrice(item);
}

export function selectLatestMonth(bills: Array<BillSummary | BillDetail>): string {
  const months = Array.from(new Set(bills.map(getMonthKey))).sort();
  return months.at(-1) || new Date().toISOString().slice(0, 7);
}

function filterBillsByMonth<T extends BillSummary | BillDetail>(bills: T[], month: string): T[] {
  return bills.filter((bill) => getMonthKey(bill) === month);
}

function sortRecentBills(bills: BillSummary[]): BillSummary[] {
  return [...bills].sort((left, right) => right.uploaded_at.localeCompare(left.uploaded_at)).slice(0, 5);
}

function aggregateData(bills: BillDetail[], month: string) {
  const monthBills = filterBillsByMonth(bills, month);
  const totalSpend = monthBills.reduce((sum, bill) => sum + toNumber(bill.total_amount), 0);
  const billCount = monthBills.length;
  const averageBill = billCount ? totalSpend / billCount : 0;

  const monthlyBuckets = new Map<string, number>();
  const categoryBuckets = new Map<string, number>();
  const storeBuckets = new Map<string, number>();

  for (const bill of bills) {
    const monthKey = getMonthKey(bill);
    monthlyBuckets.set(monthKey, (monthlyBuckets.get(monthKey) || 0) + toNumber(bill.total_amount));
  }

  for (const bill of monthBills) {
    const storeName = bill.store_name || "Unknown Store";
    storeBuckets.set(storeName, (storeBuckets.get(storeName) || 0) + toNumber(bill.total_amount));

    for (const item of bill.items || []) {
      const category = getItemCategory(item);
      categoryBuckets.set(category, (categoryBuckets.get(category) || 0) + getItemTotalPrice(item));
    }
  }

  const trend = [...monthlyBuckets.entries()]
    .sort(([left], [right]) => left.localeCompare(right))
    .slice(-6)
    .map(([label, value]) => ({ label, value }));

  const categoryBreakdown = [...categoryBuckets.entries()]
    .sort((left, right) => right[1] - left[1])
    .map(([label, value]) => ({ label, value }));

  const storeBreakdown = [...storeBuckets.entries()]
    .sort((left, right) => right[1] - left[1])
    .map(([label, value]) => ({ label, value }));

  return {
    monthBills,
    totalSpend,
    billCount,
    averageBill,
    trend,
    categoryBreakdown,
    storeBreakdown,
    topStore: storeBreakdown[0]?.label || null
  };
}

export function buildDashboardInsights(bills: BillDetail[], month?: string): DashboardInsights {
  const selectedMonth = month || selectLatestMonth(bills);
  const { monthBills, totalSpend, billCount, averageBill, trend, categoryBreakdown, storeBreakdown, topStore } =
    aggregateData(bills, selectedMonth);

  return {
    month: selectedMonth,
    total_spend: totalSpend,
    bill_count: billCount,
    average_bill: averageBill,
    top_store: topStore,
    trend,
    category_breakdown: categoryBreakdown,
    store_breakdown: storeBreakdown,
    recent_bills: sortRecentBills(
      monthBills.map((bill) => ({
        id: bill.id,
        source_file_name: bill.source_file_name,
        store_name: bill.store_name,
        bill_date: bill.bill_date,
        uploaded_at: bill.uploaded_at,
        status: bill.status,
        total_amount: bill.total_amount,
        currency: bill.currency
      }))
    )
  };
}

function computeBudgetStatus(utilization: number): "on_track" | "watch" | "over" {
  if (utilization >= 1) {
    return "over";
  }
  if (utilization >= 0.85) {
    return "watch";
  }
  return "on_track";
}

export function buildBudgetOverview(bills: BillDetail[], month?: string): BudgetOverview {
  const selectedMonth = month || selectLatestMonth(bills);
  const { monthBills, totalSpend } = aggregateData(bills, selectedMonth);
  const monthKeys = [...new Set(bills.map(getMonthKey))];
  const monthlyTotals = monthKeys.map((monthKey) =>
    bills.filter((bill) => getMonthKey(bill) === monthKey).reduce((sum, bill) => sum + toNumber(bill.total_amount), 0)
  );
  const averageMonthlySpend = monthlyTotals.length
    ? monthlyTotals.reduce((sum, value) => sum + value, 0) / monthlyTotals.length
    : totalSpend;
  const totalBudget = Math.max(
    totalSpend * DEFAULT_MONTHLY_BUDGET_FACTOR,
    averageMonthlySpend * DEFAULT_MONTHLY_BUDGET_FACTOR
  );
  const utilization = totalBudget > 0 ? totalSpend / totalBudget : 0;

  const categoryTotals = new Map<string, number>();
  for (const bill of monthBills) {
    for (const item of bill.items || []) {
      const category = getItemCategory(item);
      categoryTotals.set(category, (categoryTotals.get(category) || 0) + getItemTotalPrice(item));
    }
  }

  const historicalCategoryTotals = new Map<string, number>();
  for (const bill of bills) {
    for (const item of bill.items || []) {
      const category = getItemCategory(item);
      historicalCategoryTotals.set(
        category,
        (historicalCategoryTotals.get(category) || 0) + getItemTotalPrice(item)
      );
    }
  }

  const categories: BudgetCategoryRow[] = [...categoryTotals.entries()]
    .map(([category, spent]) => {
      const historicalAverage = (historicalCategoryTotals.get(category) || spent) / Math.max(1, monthKeys.length);
      const budget = Math.max(spent * DEFAULT_MONTHLY_BUDGET_FACTOR, historicalAverage * DEFAULT_MONTHLY_BUDGET_FACTOR);
      const remaining = budget - spent;
      const categoryUtilization = budget > 0 ? spent / budget : 0;
      return {
        category,
        spent,
        budget,
        remaining,
        utilization: categoryUtilization,
        status: computeBudgetStatus(categoryUtilization)
      };
    })
    .sort((left, right) => right.spent - left.spent);

  const alerts: BudgetAlert[] = [];
  if (utilization >= 1) {
    alerts.push({
      id: "budget-over",
      title: "Monthly budget exceeded",
      message: "Your total spend is above the suggested monthly budget for this period.",
      severity: "critical",
      category: null,
      related_bill_id: monthBills[0]?.id || null
    });
  } else if (utilization >= 0.85) {
    alerts.push({
      id: "budget-watch",
      title: "Monthly budget is nearing its limit",
      message: "You are close to the suggested monthly budget. Keep an eye on remaining spend.",
      severity: "warning",
      category: null,
      related_bill_id: monthBills[0]?.id || null
    });
  }

  for (const category of categories) {
    if (category.utilization >= 0.95) {
      alerts.push({
        id: `cat-${normalizeText(category.category)}`,
        title: `${category.category} is over its suggested budget`,
        message: `Spending in ${category.category} is running hot this month.`,
        severity: "warning",
        category: category.category,
        related_bill_id: monthBills[0]?.id || null
      });
    }
  }

  return {
    month: selectedMonth,
    total_budget: totalBudget,
    spent: totalSpend,
    remaining: totalBudget - totalSpend,
    utilization,
    status: computeBudgetStatus(utilization),
    categories,
    alerts
  };
}

export function buildRecommendations(bills: BillDetail[], month?: string): RecommendationResponse {
  const selectedMonth = month || selectLatestMonth(bills);
  const monthBills = filterBillsByMonth(bills, selectedMonth);
  const groupedItems = new Map<
    string,
    Array<{
      bill_id: string;
      store: string;
      item: BillDetail["items"][number];
    }>
  >();

  for (const bill of monthBills) {
    for (const item of bill.items || []) {
      const key = normalizeText(getItemName(item));
      if (!key) {
        continue;
      }
      const entries = groupedItems.get(key) || [];
      entries.push({
        bill_id: bill.id,
        store: bill.store_name || "Unknown Store",
        item
      });
      groupedItems.set(key, entries);
    }
  }

  const recommendations: RecommendationCard[] = [];

  for (const [key, entries] of groupedItems.entries()) {
    if (entries.length < 2) {
      continue;
    }

    const priced = entries
      .map((entry) => ({
        bill_id: entry.bill_id,
        store: entry.store,
        item: entry.item,
        unit_price: getItemUnitPrice(entry.item),
        quantity: getItemQuantity(entry.item),
        total_price: getItemTotalPrice(entry.item)
      }))
      .filter((entry) => entry.unit_price > 0)
      .sort((left, right) => left.unit_price - right.unit_price);

    if (priced.length < 2) {
      continue;
    }

    const cheapest = priced[0];
    const priciest = priced[priced.length - 1];
    const savingsPerUnit = priciest.unit_price - cheapest.unit_price;
    if (savingsPerUnit <= 0.01) {
      continue;
    }

    const relatedBillIds = Array.from(new Set(priced.map((entry) => entry.bill_id)));
    const confidence = Math.min(0.98, 0.68 + priced.length * 0.08);

    recommendations.push({
      id: `rec-${key}`,
      title: `Buy ${cheapest.item.name || key} from ${cheapest.store}`,
      summary: `${cheapest.item.name || key} is cheapest at ${cheapest.store} at INR ${cheapest.unit_price.toFixed(2)} per unit.`,
      reason: `Across ${priced.length} receipts in ${selectedMonth}, ${cheapest.store} had the lowest observed unit price.`,
      confidence,
      estimated_savings: savingsPerUnit,
      related_bill_ids: relatedBillIds,
      items: priced.slice(0, 4).map((entry): RecommendationItem => ({
        name: getItemName(entry.item),
        store: entry.store,
        quantity: entry.quantity,
        unit_price: entry.unit_price,
        total_price: entry.total_price,
        bill_id: entry.bill_id,
        category: getItemCategory(entry.item)
      })),
      cta_prompt: `Show me the cheapest place to buy ${cheapest.item.name || key}.`
    });
  }

  return {
    month: selectedMonth,
    recommendations: recommendations.sort((left, right) => right.estimated_savings - left.estimated_savings).slice(0, 5)
  };
}
