import Link from "next/link";

import type { BillSummary } from "@/lib/types";
import { formatCurrency, formatDate, formatStatus } from "@/lib/utils";

type BillCardProps = {
  bill: BillSummary;
};

export function BillCard({ bill }: BillCardProps) {
  return (
    <article className="panel">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="eyebrow">Receipt</p>
          <h2 className="mt-3 font-display text-2xl text-ink">
            {bill.store_name || "Unknown Store"}
          </h2>
          <p className="mt-2 text-sm text-ink/65">
            {bill.source_file_name || "Unnamed upload"} · {formatDate(bill.bill_date)}
          </p>
        </div>

        <span className="rounded-full bg-oat px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-ember">
          {formatStatus(bill.status)}
        </span>
      </div>

      <div className="mt-6 flex items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-moss">Total</p>
          <p className="mt-2 text-xl font-semibold text-ink">
            {formatCurrency(bill.total_amount, bill.currency)}
          </p>
        </div>

        <Link href={`/bills/${bill.id}`} className="cta-secondary">
          View Detail
        </Link>
      </div>
    </article>
  );
}
