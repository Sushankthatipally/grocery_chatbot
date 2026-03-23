import Link from "next/link";

import type { BudgetAlert } from "@/lib/types";

type BudgetAlertsListProps = {
  alerts: BudgetAlert[];
};

export function BudgetAlertsList({ alerts }: BudgetAlertsListProps) {
  return (
    <section className="panel">
      <p className="eyebrow">Alerts</p>
      <h2 className="mt-2 font-display text-2xl text-ink">Budget alerts</h2>

      <div className="mt-5 space-y-3">
        {alerts.length ? (
          alerts.map((alert) => (
            <article
              key={alert.id}
              className={`rounded-[22px] border p-4 ${
                alert.severity === "critical"
                  ? "border-ember/20 bg-ember/5"
                  : alert.severity === "warning"
                    ? "border-saffron/30 bg-saffron/10"
                    : "border-ink/10 bg-shell"
              }`}
            >
              <p className="text-sm font-semibold text-ink">{alert.title}</p>
              <p className="mt-2 text-sm leading-6 text-ink/70">{alert.message}</p>
              {alert.related_bill_id ? (
                <Link
                  href={`/bills/${alert.related_bill_id}`}
                  className="mt-3 inline-flex text-sm font-semibold text-ember"
                >
                  Open related bill
                </Link>
              ) : null}
            </article>
          ))
        ) : (
          <p className="text-sm text-ink/70">No alerts for this month. Nice work keeping spending in check.</p>
        )}
      </div>
    </section>
  );
}
