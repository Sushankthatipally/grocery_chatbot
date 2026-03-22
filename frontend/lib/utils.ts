import type { BillStatus } from "@/lib/types";

export function formatCurrency(amount: number | string | null, currency = "INR"): string {
  const numericAmount =
    typeof amount === "string" ? Number.parseFloat(amount) : typeof amount === "number" ? amount : 0;

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 2
  }).format(Number.isFinite(numericAmount) ? numericAmount : 0);
}

export function formatDate(value: string | null): string {
  if (!value) {
    return "No date yet";
  }

  const dateOnlyMatch = value.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  const date = dateOnlyMatch
    ? new Date(Date.UTC(Number(dateOnlyMatch[1]), Number(dateOnlyMatch[2]) - 1, Number(dateOnlyMatch[3]), 12))
    : new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric"
  }).format(date);
}

export function formatStatus(status: BillStatus): string {
  switch (status) {
    case "pending":
      return "Pending";
    case "processing":
      return "Processing";
    case "done":
      return "Done";
    case "failed":
      return "Failed";
    default:
      return status;
  }
}
