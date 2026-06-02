"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, Download } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, Select } from "@/components/ui";
import { api, API_BASE_URL } from "@/lib/api";

export default function ExportPage() {
  const params = useParams<{ projectId: string }>();
  const [mode, setMode] = useState("review_mode");
  const [result, setResult] = useState<{ file_name: string; download_url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function exportFile() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.exportDocx(params.projectId, mode));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div>
        <Link href={`/projects/${params.projectId}/qa`} className="inline-flex items-center gap-1 text-sm text-muted hover:text-brand">
          <ArrowLeft size={15} aria-hidden="true" />
          Back to QA
        </Link>
        <h1 className="mt-2 text-2xl font-semibold text-ink">Word Export</h1>
      </div>
      <section className="mt-5 max-w-2xl rounded-lg border border-border bg-panel p-5">
        <label className="grid gap-2 text-sm font-medium text-ink">
          Export mode
          <Select value={mode} onChange={(event) => setMode(event.target.value)}>
            <option value="review_mode">Review mode</option>
            <option value="clean_mode">Clean mode</option>
          </Select>
        </label>
        <p className="mt-3 text-sm leading-6 text-muted">
          Review mode includes evidence IDs and QA appendix. Clean mode exports only CTD headings, body text, and tables.
        </p>
        {error ? <div className="mt-4 rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}
        <div className="mt-5 flex items-center gap-3">
          <Button onClick={exportFile} disabled={busy}>
            <Download size={16} aria-hidden="true" />
            Export Word
          </Button>
          {result ? (
            <a href={`${API_BASE_URL}${result.download_url}`} className="text-sm font-medium text-brand hover:underline">
              Download {result.file_name}
            </a>
          ) : null}
        </div>
      </section>
    </AppShell>
  );
}

