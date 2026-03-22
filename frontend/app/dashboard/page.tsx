import { BillCard } from "@/components/bill-card";
import { BillUploader } from "@/components/bill-uploader";
import { listBills } from "@/lib/api";
import type { BillSummary } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function DashboardPage() {
  let bills: BillSummary[] = [];
  let loadError: string | null = null;

  try {
    bills = await listBills();
  } catch (error) {
    loadError =
      error instanceof Error
        ? error.message
        : "Could not reach the backend. Start FastAPI and MongoDB, then refresh.";
  }

  return (
    <div className="space-y-8">
      <section className="hero-card">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="eyebrow">Dashboard</p>
            <h1 className="section-title mt-3">Upload a receipt and review the bill history.</h1>
            <p className="mt-4 max-w-2xl text-base leading-7 text-ink/75">
              Upload a bill, let Gemini convert it into structured JSON, and keep that same parsed
              response stored in MongoDB for later chat questions.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <span className="stat-chip">{bills.length} bills visible</span>
            <span className="stat-chip">Gemini + MongoDB flow</span>
          </div>
        </div>
      </section>

      <BillUploader />

      {loadError ? (
        <section className="panel">
          <p className="eyebrow">Connection</p>
          <h2 className="mt-3 font-display text-2xl text-ink">Backend unavailable</h2>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-ink/75">{loadError}</p>
        </section>
      ) : bills.length ? (
        <section className="grid gap-5 lg:grid-cols-2">
          {bills.map((bill) => (
            <BillCard key={bill.id} bill={bill} />
          ))}
        </section>
      ) : (
        <section className="panel">
          <p className="eyebrow">History</p>
          <h2 className="mt-3 font-display text-2xl text-ink">No bills stored yet</h2>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-ink/75">
            Upload your first receipt to create a MongoDB record and make it available to the chat
            assistant.
          </p>
        </section>
      )}
    </div>
  );
}
