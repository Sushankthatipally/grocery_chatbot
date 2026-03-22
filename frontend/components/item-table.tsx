import type { BillItem } from "@/lib/types";
import { formatCurrency } from "@/lib/utils";

type ItemTableProps = {
  items: BillItem[];
  currency: string;
};

export function ItemTable({ items, currency }: ItemTableProps) {
  if (items.length === 0) {
    return (
      <div className="rounded-[22px] border border-dashed border-ink/20 bg-shell p-6 text-sm text-ink/70">
        No line items are stored for this bill yet.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-[22px] border border-ink/10">
      <table className="min-w-full border-collapse">
        <thead className="bg-oat text-left text-xs uppercase tracking-[0.18em] text-ink/60">
          <tr>
            <th className="px-4 py-3">Item</th>
            <th className="px-4 py-3">Category</th>
            <th className="px-4 py-3">Qty</th>
            <th className="px-4 py-3">Total</th>
          </tr>
        </thead>
        <tbody className="bg-white/85 text-sm text-ink/80">
          {items.map((item) => (
            <tr key={item.id} className="border-t border-ink/8">
              <td className="px-4 py-3 font-medium text-ink">{item.name}</td>
              <td className="px-4 py-3">{item.category || "Uncategorized"}</td>
              <td className="px-4 py-3">{item.quantity ?? "-"}</td>
              <td className="px-4 py-3">
                {formatCurrency(item.total_price ?? item.unit_price ?? 0, currency)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
