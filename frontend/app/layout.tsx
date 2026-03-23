import type { Metadata } from "next";
import Link from "next/link";

import "./globals.css";

export const metadata: Metadata = {
  title: "GroceryLens",
  description: "Smart bill scanner and grocery spending assistant."
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">
          <header className="topbar">
            <div>
              <Link href="/" className="font-display text-2xl text-ink">
                GroceryLens
              </Link>
              <p className="mt-1 max-w-xl text-sm text-ink/70">
                Upload receipts, review extracted purchases, and ask spending questions in plain
                language.
              </p>
            </div>

            <nav className="nav-links">
              <Link href="/" className="nav-pill">
                Home
              </Link>
              <Link href="/dashboard" className="nav-pill">
                Dashboard
              </Link>
              <Link href="/dashboard/budgets" className="nav-pill">
                Budgets
              </Link>
              <Link href="/chat" className="nav-pill">
                Chat
              </Link>
            </nav>
          </header>

          <main className="flex-1">{children}</main>
        </div>
      </body>
    </html>
  );
}
