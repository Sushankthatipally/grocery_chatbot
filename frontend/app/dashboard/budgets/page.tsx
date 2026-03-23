import Link from "next/link";

import { BudgetEditor } from "@/components/budget-editor";
import { BillUploader } from "@/components/bill-uploader";
import { BudgetAlertsList } from "@/components/budget-alerts-list";
import { BudgetCategoryTable } from "@/components/budget-category-table";
import { BudgetOverviewCard } from "@/components/budget-overview";
import { getBudgetOverview, listBills, loadBillDetails } from "@/lib/api";
import { buildBudgetOverview, selectLatestMonth } from "@/lib/insights";
import type { BillDetail, BillSummary, BudgetOverview } from "@/lib/types";

export const dynamic = "force-dynamic";

type BudgetsPageProps = {
  searchParams: Promise<{ month?: string }>;
};

export default async function BudgetsPage({ searchParams }: BudgetsPageProps) {
  const params = await searchParams;
  let bills: BillSummary[] = [];
  let billDetails: BillDetail[] = [];
  let budgetFromApi: BudgetOverview | null = null;
  let loadError: string | null = null;

  try {
    bills = await listBills();
    billDetails = await loadBillDetails(bills);
  } catch (error) {
    loadError =
      error instanceof Error
        ? error.message
        : "Could not reach the backend. Start FastAPI and MongoDB, then refresh.";
  }

  const month = params.month || selectLatestMonth(billDetails);
  try {
    budgetFromApi = await getBudgetOverview(month);
  } catch {
    budgetFromApi = null;
  }
  const budget = budgetFromApi || buildBudgetOverview(billDetails, month);

  return (
    <div className="space-y-8">
      <section className="hero-card">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="eyebrow">Budgets</p>
            <h1 className="section-title mt-3">Monthly budget, alerts, and expense viewer.</h1>
            <p className="mt-4 max-w-2xl text-base leading-7 text-ink/75">
              Review a month, compare spend against the suggested budget, and inspect category
              alerts without leaving the dashboard flow.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <Link href="/dashboard" className="cta-secondary">
              Back to overview
            </Link>
          </div>
        </div>
      </section>

      <section className="panel flex flex-wrap items-end gap-4">
        <div className="min-w-[220px]">
          <p className="eyebrow">Month</p>
          <form method="get" action="/dashboard/budgets" className="mt-3 flex gap-3">
            <input
              type="month"
              name="month"
              defaultValue={month}
              className="rounded-full border border-ink/15 bg-white px-4 py-3 text-sm text-ink outline-none"
            />
            <button type="submit" className="cta-primary">
              View month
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
      ) : (
        <>
          <div className="grid gap-5 lg:grid-cols-[1fr_0.95fr]">
            <BudgetOverviewCard budget={budget} />
            <BudgetEditor month={month} budget={budget} />
          </div>

          <div className="grid gap-5 lg:grid-cols-[1.2fr_0.8fr]">
            <BudgetCategoryTable categories={budget.categories} />
            <BudgetAlertsList alerts={budget.alerts} />
          </div>
        </>
      )}
    </div>
  );
}
