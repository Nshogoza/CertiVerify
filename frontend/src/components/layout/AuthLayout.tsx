import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { Wordmark } from "@/components/brand/Wordmark";

export function AuthLayout({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-paper-50 px-4 py-12">
      <div className="w-full max-w-sm">
        <Link to="/" className="mb-8 flex justify-center">
          <Wordmark />
        </Link>
        <div className="border-2 border-ink-900 bg-paper-100 p-8 shadow-stamp">
          <h1 className="font-display text-xl font-semibold text-ink-900">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-ink-500">{subtitle}</p>}
          <div className="mt-6">{children}</div>
        </div>
      </div>
    </div>
  );
}
