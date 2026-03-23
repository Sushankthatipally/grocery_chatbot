import { formatCurrency } from "@/lib/utils";

type ChartDatum = {
  label: string;
  value: number;
};

type BarSectionProps = {
  title: string;
  subtitle: string;
  data: ChartDatum[];
  currency?: boolean;
};

export function BarSection({ title, subtitle, data, currency = true }: BarSectionProps) {
  const maxValue = Math.max(...data.map((entry) => entry.value), 1);

  return (
    <section className="panel">
      <div className="flex items-end justify-between gap-4">
        <div>
          <p className="eyebrow">{title}</p>
          <h2 className="mt-2 font-display text-2xl text-ink">{subtitle}</h2>
        </div>
      </div>

      <div className="mt-6 space-y-4">
        {data.length ? (
          data.map((entry) => (
            <div key={entry.label} className="space-y-2">
              <div className="flex items-center justify-between gap-4 text-sm">
                <span className="font-medium text-ink">{entry.label}</span>
                <span className="text-ink/65">
                  {currency ? formatCurrency(entry.value) : entry.value.toFixed(0)}
                </span>
              </div>
              <div className="h-3 overflow-hidden rounded-full bg-oat">
                <div
                  className="h-full rounded-full bg-ink transition-all"
                  style={{ width: `${(entry.value / maxValue) * 100}%` }}
                />
              </div>
            </div>
          ))
        ) : (
          <p className="text-sm text-ink/70">No data yet for this period.</p>
        )}
      </div>
    </section>
  );
}
