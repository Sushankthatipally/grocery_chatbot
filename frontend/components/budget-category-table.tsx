import { formatCurrency } from "@/lib/utils";

import type { BudgetCategoryRow } from "@/lib/types";

type BudgetCategoryTableProps = {
  categories: BudgetCategoryRow[];
};

export function BudgetCategoryTable({ categories }: BudgetCategoryTableProps) {
  return (
    <section className="panel">
      <p className="eyebrow">Categories</p>
      <h2 className="mt-2 font-display text-2xl text-ink">Budget by category</h2>

      <div className="mt-5 overflow-hidden rounded-[22px] border border-ink/10">
        <table className="min-w-full border-collapse">
          <thead className="bg-oat text-left text-xs uppercase tracking-[0.18em] text-ink/60">
            <tr>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Spent</th>
              <th className="px-4 py-3">Budget</th>
              <th className="px-4 py-3">Remaining</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="bg-white/85 text-sm text-ink/80">
            {categories.map((category) => (
              <tr key={category.category} className="border-t border-ink/8">
                <td className="px-4 py-3 font-medium text-ink">{category.category}</td>
                <td className="px-4 py-3">{formatCurrency(category.spent)}</td>
                <td className="px-4 py-3">{formatCurrency(category.budget)}</td>
                <td className="px-4 py-3">{formatCurrency(category.remaining)}</td>
                <td className="px-4 py-3">
                  <span className="rounded-full bg-shell px-3 py-1 text-xs font-semibold uppercase tracking-[0.16em]">
                    {category.status.replace("_", " ")}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
