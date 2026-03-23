"use client";

import { useMemo, useState, useTransition } from "react";

import { updateBudget } from "@/lib/api";
import type { BudgetCategoryInput, BudgetOverview } from "@/lib/types";

type BudgetEditorProps = {
  month: string;
  budget: BudgetOverview;
};

export function BudgetEditor({ month, budget }: BudgetEditorProps) {
  const initialRows = useMemo<BudgetCategoryInput[]>(
    () =>
      budget.categories.length
        ? budget.categories.map((category) => ({
            category: category.category,
            limit_amount: category.budget
          }))
        : [{ category: "Staples", limit_amount: 0 }],
    [budget.categories]
  );

  const [totalBudget, setTotalBudget] = useState(
    budget.total_budget > 0 ? String(budget.total_budget) : ""
  );
  const [rows, setRows] = useState<BudgetCategoryInput[]>(initialRows);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function updateRow(index: number, next: BudgetCategoryInput) {
    setRows((current) => current.map((row, rowIndex) => (rowIndex === index ? next : row)));
  }

  function addRow() {
    setRows((current) => [...current, { category: "", limit_amount: 0 }]);
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);
    setError(null);

    startTransition(async () => {
      try {
        await updateBudget(month, {
          total_budget: totalBudget ? Number(totalBudget) : null,
          category_budgets: rows.filter((row) => row.category.trim())
        });
        setMessage("Budget saved. Refresh the page to load the updated alerts and totals.");
      } catch (budgetError) {
        setError(budgetError instanceof Error ? budgetError.message : "Could not save the budget.");
      }
    });
  }

  return (
    <section className="panel">
      <p className="eyebrow">Editor</p>
      <h2 className="mt-2 font-display text-2xl text-ink">Set monthly budget</h2>
      <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
        <label className="block">
          <span className="text-sm font-semibold text-ink">Total budget</span>
          <input
            type="number"
            min="0"
            step="0.01"
            value={totalBudget}
            onChange={(event) => setTotalBudget(event.target.value)}
            className="mt-2 w-full rounded-[18px] border border-ink/12 bg-white px-4 py-3 text-sm text-ink outline-none"
            placeholder="12000"
          />
        </label>

        <div className="space-y-3">
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm font-semibold text-ink">Category budgets</p>
            <button type="button" className="cta-secondary !px-4 !py-2" onClick={addRow}>
              Add category
            </button>
          </div>
          {rows.map((row, index) => (
            <div key={`${row.category}-${index}`} className="grid gap-3 md:grid-cols-[1fr_180px]">
              <input
                type="text"
                value={row.category}
                onChange={(event) => updateRow(index, { ...row, category: event.target.value })}
                className="rounded-[18px] border border-ink/12 bg-white px-4 py-3 text-sm text-ink outline-none"
                placeholder="Vegetables"
              />
              <input
                type="number"
                min="0"
                step="0.01"
                value={row.limit_amount}
                onChange={(event) =>
                  updateRow(index, { ...row, limit_amount: Number(event.target.value) })
                }
                className="rounded-[18px] border border-ink/12 bg-white px-4 py-3 text-sm text-ink outline-none"
                placeholder="2500"
              />
            </div>
          ))}
        </div>

        <button type="submit" className="cta-primary" disabled={isPending}>
          {isPending ? "Saving..." : "Save Budget"}
        </button>
        {message ? <p className="text-sm font-semibold text-moss">{message}</p> : null}
        {error ? <p className="text-sm font-semibold text-ember">{error}</p> : null}
      </form>
    </section>
  );
}
