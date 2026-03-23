import { formatCurrency } from "@/lib/utils";

import type { BudgetOverview } from "@/lib/types";

type BudgetOverviewProps = {
  budget: BudgetOverview;
};

function statusLabel(status: BudgetOverview["status"]): string {
  switch (status) {
    case "on_track":
      return "On track";
    case "watch":
      return "Watch";
    case "over":
      return "Over budget";
    case "unset":
      return "Not set";
    default:
      return status;
  }
}

export function BudgetOverviewCard({ budget }: BudgetOverviewProps) {
  return (
    <section className="panel">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="eyebrow">Budget</p>
          <h2 className="mt-2 font-display text-2xl text-ink">Monthly budget snapshot</h2>
          <p className="mt-3 text-sm leading-7 text-ink/75">
            Suggested budget for {budget.month} based on your saved receipt history.
          </p>
        </div>
        <span className="stat-chip">{statusLabel(budget.status)}</span>
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-3">
        <article className="rounded-[22px] bg-shell p-4">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-moss">Budget</p>
          <p className="mt-2 text-2xl font-semibold text-ink">
            {budget.status === "unset" ? "Not set" : formatCurrency(budget.total_budget)}
          </p>
        </article>
        <article className="rounded-[22px] bg-shell p-4">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-moss">Spent</p>
          <p className="mt-2 text-2xl font-semibold text-ink">{formatCurrency(budget.spent)}</p>
        </article>
        <article className="rounded-[22px] bg-shell p-4">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-moss">Remaining</p>
          <p className="mt-2 text-2xl font-semibold text-ink">
            {budget.status === "unset" ? "Not set" : formatCurrency(budget.remaining)}
          </p>
        </article>
      </div>

      <div className="mt-5 h-3 overflow-hidden rounded-full bg-oat">
        <div
          className={`h-full rounded-full ${
            budget.status === "over" ? "bg-ember" : budget.status === "watch" ? "bg-saffron" : "bg-moss"
          }`}
          style={{ width: `${Math.min(100, budget.utilization * 100)}%` }}
        />
      </div>
    </section>
  );
}
