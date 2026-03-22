import Link from "next/link";
import { notFound } from "next/navigation";

import { ItemTable } from "@/components/item-table";
import { getBill } from "@/lib/api";
import { formatCurrency, formatDate, formatStatus } from "@/lib/utils";

export const dynamic = "force-dynamic";

type BillDetailPageProps = {
  params: Promise<{ id: string }>;
};

export default async function BillDetailPage({ params }: BillDetailPageProps) {
  const { id } = await params;
  const bill = await getBill(id);

  if (!bill) {
    notFound();
  }

  return (
    <div className="space-y-6">
      <section className="hero-card">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <p className="eyebrow">Bill Detail</p>
            <h1 className="section-title mt-3">{bill.store_name || "Unknown Store"}</h1>
            <p className="mt-4 max-w-2xl text-base leading-7 text-ink/75">
              Use this view to inspect the parsed line items, compare the supporting OCR text, and
              review the exact Gemini JSON saved for this receipt.
            </p>
          </div>

          <Link href="/dashboard" className="cta-secondary">
            Back to Dashboard
          </Link>
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-4">
        <article className="panel">
          <p className="eyebrow">Status</p>
          <p className="mt-3 text-lg font-semibold text-ink">{formatStatus(bill.status)}</p>
        </article>
        <article className="panel">
          <p className="eyebrow">Bill Date</p>
          <p className="mt-3 text-lg font-semibold text-ink">{formatDate(bill.bill_date)}</p>
        </article>
        <article className="panel">
          <p className="eyebrow">Total</p>
          <p className="mt-3 text-lg font-semibold text-ink">
            {formatCurrency(bill.total_amount, bill.currency)}
          </p>
        </article>
        <article className="panel">
          <p className="eyebrow">Source</p>
          <p className="mt-3 truncate text-lg font-semibold text-ink">
            {bill.source_file_name || "Uploaded receipt"}
          </p>
        </article>
      </section>

      <section className="grid gap-5 lg:grid-cols-[1.2fr_0.8fr]">
        <article className="panel">
          <div className="flex items-center justify-between">
            <div>
              <p className="eyebrow">Items</p>
              <h2 className="mt-2 font-display text-2xl text-ink">Parsed line items</h2>
            </div>
          </div>
          <div className="mt-5">
            <ItemTable items={bill.items} currency={bill.currency} />
          </div>
        </article>

        <div className="space-y-5">
          <article className="panel">
            <p className="eyebrow">Raw OCR</p>
            <h2 className="mt-2 font-display text-2xl text-ink">Supporting text</h2>
            <pre className="mt-5 overflow-x-auto whitespace-pre-wrap rounded-[22px] bg-ink p-4 text-sm leading-7 text-shell">
              {bill.raw_text || "No OCR text has been stored for this bill yet."}
            </pre>
          </article>

          <article className="panel">
            <p className="eyebrow">Stored JSON</p>
            <h2 className="mt-2 font-display text-2xl text-ink">Gemini response</h2>
            <pre className="mt-5 overflow-x-auto whitespace-pre-wrap rounded-[22px] bg-ink p-4 text-sm leading-7 text-shell">
              {bill.gemini_payload
                ? JSON.stringify(bill.gemini_payload, null, 2)
                : "No Gemini JSON has been stored for this bill yet."}
            </pre>
          </article>
        </div>
      </section>
    </div>
  );
}
