import { formatCurrency } from "@/lib/utils";

type MetricGridProps = {
  month: string;
  totalSpend: number;
  billCount: number;
  averageBill: number;
  topStore: string | null;
};

function metricToneClass(label: string): string {
  switch (label) {
    case "Month":
      return "text-ember";
    case "Bills":
      return "text-moss";
    case "Top Store":
      return "text-ink";
    default:
      return "text-ink";
  }
}

export function MetricGrid({ month, totalSpend, billCount, averageBill, topStore }: MetricGridProps) {
  const metrics = [
    { label: "Month", value: month },
    { label: "Total Spend", value: formatCurrency(totalSpend) },
    { label: "Bills", value: String(billCount) },
    { label: "Average Bill", value: formatCurrency(averageBill) },
    { label: "Top Store", value: topStore || "Unknown" }
  ];

  return (
    <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
      {metrics.map((metric) => (
        <article key={metric.label} className="panel">
          <p className="eyebrow">{metric.label}</p>
          <p className={`mt-3 text-2xl font-semibold ${metricToneClass(metric.label)}`}>{metric.value}</p>
        </article>
      ))}
    </section>
  );
}
