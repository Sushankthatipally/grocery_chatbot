import Link from "next/link";

export default function HomePage() {
  return (
    <div className="space-y-8">
      <section className="hero-card">
        <p className="eyebrow">Receipt Intelligence</p>
        <div className="mt-4 grid gap-8 lg:grid-cols-[1.25fr_0.75fr]">
          <div>
            <h1 className="section-title max-w-3xl">
              Turn messy grocery bills into clean data and useful answers.
            </h1>
            <p className="mt-5 max-w-2xl text-lg leading-8 text-ink/75">
              GroceryLens is built for a simple loop: upload a bill, review the extracted line
              items, and ask questions like &quot;How much did I spend on vegetables this
              month?&quot;
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/dashboard" className="cta-primary">
                Open Dashboard
              </Link>
              <Link href="/chat" className="cta-secondary">
                Try Chat View
              </Link>
            </div>
          </div>

          <div className="panel-muted">
            <p className="text-sm font-semibold uppercase tracking-[0.22em] text-moss">
              First milestone
            </p>
            <ul className="mt-4 space-y-3 text-sm leading-7 text-ink/75">
              <li>Monorepo scaffold with frontend and backend structure</li>
              <li>Mock OCR and parsing services behind clean backend interfaces</li>
              <li>Bill upload, detail, and chat surfaces ready for live integration</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-3">
        <article className="panel">
          <p className="eyebrow">1. Upload</p>
          <h2 className="mt-3 font-display text-2xl text-ink">Bill intake</h2>
          <p className="mt-3 text-sm leading-7 text-ink/75">
            Accept image and PDF uploads, save them safely, and track bill processing status.
          </p>
        </article>

        <article className="panel">
          <p className="eyebrow">2. Parse</p>
          <h2 className="mt-3 font-display text-2xl text-ink">Structured extraction</h2>
          <p className="mt-3 text-sm leading-7 text-ink/75">
            Use real OCR and deterministic receipt parsing now, while keeping the provider boundary
            open for future Google Vision or LLM upgrades.
          </p>
        </article>

        <article className="panel">
          <p className="eyebrow">3. Ask</p>
          <h2 className="mt-3 font-display text-2xl text-ink">Grounded chat</h2>
          <p className="mt-3 text-sm leading-7 text-ink/75">
            Answer spending questions only from stored bill data, with room to grow into tool-based
            AI later.
          </p>
        </article>
      </section>
    </div>
  );
}
