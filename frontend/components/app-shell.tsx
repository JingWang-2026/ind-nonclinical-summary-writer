import Link from "next/link";
import type { ReactNode } from "react";
import { ClipboardCheck, Database, FileText } from "lucide-react";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen">
      <header className="border-b border-border bg-panel/95">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <Link href="/projects" className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-md bg-brand text-white">
              <FileText size={19} aria-hidden="true" />
            </span>
            <span>
              <span className="block text-sm font-semibold">IND Nonclinical Writer</span>
              <span className="block text-xs text-muted">CTD 2.4 / 2.6 evidence workspace</span>
            </span>
          </Link>
          <nav className="hidden items-center gap-2 text-sm text-muted sm:flex">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border px-3 py-1.5">
              <Database size={15} aria-hidden="true" />
              Local storage
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border px-3 py-1.5">
              <ClipboardCheck size={15} aria-hidden="true" />
              Phase 0-3
            </span>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-5 py-6">{children}</main>
    </div>
  );
}
