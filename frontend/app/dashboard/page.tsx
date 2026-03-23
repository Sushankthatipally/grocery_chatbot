import { BillCard } from "@/components/bill-card";
import { BillUploader } from "@/components/bill-uploader";
import { BudgetOverviewCard } from "@/components/budget-overview";
import { BarSection } from "@/components/dashboard/bar-section";
import { MetricGrid } from "@/components/dashboard/metric-grid";
import { RecommendationsPanel } from "@/components/recommendations-panel";
import { getAnalyticsOverview, getBill, getBudgetOverview, getRecommendations, listBills, loadBillDetails } from "@/lib/api";
import {
  buildBudgetOverview,
  buildDashboardInsights,
  buildRecommendations,
  selectLatestMonth
} from "@/lib/insights";
import type { BillDetail, BillSummary, BudgetOverview, DashboardInsights, RecommendationResponse } from "@/lib/types";

export const dynamic = "force-dynamic";

type DashboardPageProps = {
  searchParams: Promise<{ month?: string }>;
};

export default async function DashboardPage({ searchParams }: DashboardPageProps) {
  const params = await searchParams;
  let bills: BillSummary[] = [];
  let loadError: string | null = null;
  let billDetails: BillDetail[] = [];
  let insightsFromApi: DashboardInsights | null = null;
  let budgetFromApi: BudgetOverview | null = null;
  let recommendationsFromApi: RecommendationResponse | null = null;

  try {
    bills = await listBills();
    billDetails = await loadBillDetails(bills);
    if (billDetails.length === 0) {
      billDetails = (
        await Promise.all(
          bills.map(async (bill) => {
            const detail = await getBill(bill.id);
            return detail;
          })
        )
      ).filter((bill): bill is BillDetail => Boolean(bill));
    }
  } catch (error) {
    loadError =
      error instanceof Error
        ? error.message
        : "Could not reach the backend. Start FastAPI and MongoDB, then refresh.";
  }

  const selectedMonth = params.month || selectLatestMonth(billDetails);
  try {
    [insightsFromApi, budgetFromApi, recommendationsFromApi] = await Promise.all([
      getAnalyticsOverview(selectedMonth),
      getBudgetOverview(selectedMonth),
      getRecommendations(selectedMonth)
    ]);
  } catch {
    insightsFromApi = null;
    budgetFromApi = null;
    recommendationsFromApi = null;
  }

  const insights = insightsFromApi || buildDashboardInsights(billDetails, selectedMonth);
  const budget = budgetFromApi || buildBudgetOverview(billDetails, selectedMonth);
  const recommendations = recommendationsFromApi || buildRecommendations(billDetails, selectedMonth);

  return (
    <div className="space-y-8">
      <section className="hero-card">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="eyebrow">Dashboard</p>
            <h1 className="section-title mt-3">Upload a receipt and review the bill history.</h1>
            <p className="mt-4 max-w-2xl text-base leading-7 text-ink/75">
              Upload a bill, let Gemini convert it into structured JSON, and keep that same parsed
              response stored in MongoDB for later chat questions.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <span className="stat-chip">{bills.length} bills visible</span>
            <span className="stat-chip">Gemini + MongoDB flow</span>
            <span className="stat-chip">{selectedMonth}</span>
          </div>
        </div>
      </section>

      <section className="panel flex flex-wrap items-end gap-4">
        <div className="min-w-[220px]">
          <p className="eyebrow">Month</p>
          <form method="get" action="/dashboard" className="mt-3 flex gap-3">
            <input
              type="month"
              name="month"
              defaultValue={selectedMonth}
              className="rounded-full border border-ink/15 bg-white px-4 py-3 text-sm text-ink outline-none"
            />
            <button type="submit" className="cta-primary">
              Update view
            </button>
          </form>
        </div>
      </section>

      <BillUploader />

      {loadError ? (
        <section className="panel">
          <p className="eyebrow">Connection</p>
          <h2 className="mt-3 font-display text-2xl text-ink">Backend unavailable</h2>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-ink/75">{loadError}</p>
        </section>
      ) : bills.length ? (
        <div className="space-y-6">
          <MetricGrid
            month={insights.month}
            totalSpend={insights.total_spend}
            billCount={insights.bill_count}
            averageBill={insights.average_bill}
            topStore={insights.top_store}
          />

          <div className="grid gap-5 lg:grid-cols-2">
            <BarSection title="Trend" subtitle="Monthly spend trend" data={insights.trend} />
            <BarSection title="Stores" subtitle="Spend by store" data={insights.store_breakdown} />
          </div>

          <div className="grid gap-5 lg:grid-cols-[1.2fr_0.8fr]">
            <BarSection
              title="Categories"
              subtitle="Category breakdown"
              data={insights.category_breakdown}
            />
            <BudgetOverviewCard budget={budget} />
          </div>

          <RecommendationsPanel
            recommendations={recommendations.recommendations}
            month={recommendations.month}
          />

          <section className="grid gap-5 lg:grid-cols-2">
            {bills.map((bill) => (
              <BillCard key={bill.id} bill={bill} />
            ))}
          </section>
        </div>
      ) : (
        <section className="panel">
          <p className="eyebrow">History</p>
          <h2 className="mt-3 font-display text-2xl text-ink">No bills stored yet</h2>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-ink/75">
            Upload your first receipt to create a MongoDB record and make it available to the chat
            assistant.
          </p>
        </section>
      )}
    </div>
  );
}
