import Link from "next/link";

import type { RecommendationCard } from "@/lib/types";
import { formatCurrency } from "@/lib/utils";

type RecommendationsPanelProps = {
  recommendations: RecommendationCard[];
  month: string;
};

export function RecommendationsPanel({ recommendations, month }: RecommendationsPanelProps) {
  return (
    <section className="panel">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="eyebrow">Recommendations</p>
          <h2 className="mt-2 font-display text-2xl text-ink">Cheapest stores from your receipts</h2>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-ink/75">
            These recommendations are derived from the bills you saved for {month}.
          </p>
        </div>
        <Link href="/dashboard/budgets" className="cta-secondary">
          View budget alerts
        </Link>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        {recommendations.length ? (
          recommendations.map((recommendation) => (
            <article
              key={recommendation.id}
              className="rounded-[24px] border border-ink/10 bg-shell p-4"
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold text-ink">{recommendation.title}</p>
                  <p className="mt-2 text-sm leading-6 text-ink/70">{recommendation.summary}</p>
                </div>
                <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-ink">
                  {Math.round(recommendation.confidence * 100)}%
                </span>
              </div>

              <div className="mt-4 grid gap-3 text-sm text-ink/75 md:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-moss">Savings</p>
                  <p className="mt-1 font-semibold text-ink">
                    {formatCurrency(recommendation.estimated_savings)}
                  </p>
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-moss">Reason</p>
                  <p className="mt-1">{recommendation.reason}</p>
                </div>
              </div>

              <div className="mt-4 space-y-2">
                {recommendation.items.map((item) => (
                  <div
                    key={`${recommendation.id}-${item.bill_id}-${item.name}`}
                    className="flex items-center justify-between gap-3 rounded-2xl bg-white px-3 py-2 text-sm"
                  >
                    <span className="font-medium text-ink">{item.name}</span>
                    <span className="text-ink/70">
                      {item.store} · {formatCurrency(item.unit_price)}
                    </span>
                  </div>
                ))}
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                <Link
                  href={`/chat?prompt=${encodeURIComponent(recommendation.cta_prompt)}`}
                  className="cta-secondary !px-4 !py-2"
                >
                  Ask in chat
                </Link>
                {recommendation.related_bill_ids[0] ? (
                  <Link
                    href={`/bills/${recommendation.related_bill_ids[0]}`}
                    className="cta-secondary !px-4 !py-2"
                  >
                    View proof bill
                  </Link>
                ) : null}
              </div>
            </article>
          ))
        ) : (
          <div className="rounded-[24px] border border-dashed border-ink/15 p-6 text-sm text-ink/70">
            Add more receipts to surface cheaper-store recommendations.
          </div>
        )}
      </div>
    </section>
  );
}
