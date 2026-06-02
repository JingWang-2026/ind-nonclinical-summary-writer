"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, Check, X } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, EmptyState, StatusBadge } from "@/components/ui";
import { api, type EvidenceRecord } from "@/lib/api";

export default function EvidencePage() {
  const params = useParams<{ projectId: string }>();
  const [items, setItems] = useState<EvidenceRecord[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setItems(await api.listEvidence(params.projectId));
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : "Failed to load evidence"));
  }, [params.projectId]);

  async function setStatus(id: string, status: string) {
    await api.updateEvidence(id, { status });
    await load();
  }

  async function confirmAll() {
    setBusy(true);
    try {
      setItems(await api.confirmAllEvidence(params.projectId));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <Header projectId={params.projectId} title="Evidence Review" />
      <div className="mt-4 flex justify-end">
        <Button onClick={confirmAll} disabled={busy}>
          <Check size={16} aria-hidden="true" />
          Confirm all pending
        </Button>
      </div>
      {error ? <div className="mt-4 rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}
      {items.length === 0 ? (
        <div className="mt-5">
          <EmptyState title="No evidence yet" body="Run Parse, Classify, then Extract from the document library." />
        </div>
      ) : (
        <div className="mt-5 overflow-x-auto rounded-lg border border-border bg-panel">
          <table className="w-full min-w-[1040px] text-left text-sm">
            <thead className="bg-canvas text-xs font-semibold text-muted">
              <tr>
                <th className="px-4 py-3">Field</th>
                <th className="px-4 py-3">Value</th>
                <th className="px-4 py-3">Unit</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Raw Text</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.map((item) => (
                <tr key={item.id} className="align-top">
                  <td className="px-4 py-3 font-medium text-ink">{item.field_name}</td>
                  <td className="px-4 py-3 text-ink">{item.field_value}</td>
                  <td className="px-4 py-3 text-muted">{item.unit || "-"}</td>
                  <td className="px-4 py-3 text-muted">{item.source_type} p.{item.page || "-"}</td>
                  <td className="max-w-lg px-4 py-3 text-xs leading-5 text-muted">{item.raw_text || "-"}</td>
                  <td className="px-4 py-3"><StatusBadge status={item.status} /></td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      <Button variant="secondary" onClick={() => setStatus(item.id, "confirmed")} aria-label="Confirm evidence">
                        <Check size={16} aria-hidden="true" />
                      </Button>
                      <Button variant="secondary" onClick={() => setStatus(item.id, "rejected")} aria-label="Reject evidence">
                        <X size={16} aria-hidden="true" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}

function Header({ projectId, title }: { projectId: string; title: string }) {
  return (
    <div>
      <Link href={`/projects/${projectId}/documents`} className="inline-flex items-center gap-1 text-sm text-muted hover:text-brand">
        <ArrowLeft size={15} aria-hidden="true" />
        Back to library
      </Link>
      <h1 className="mt-2 text-2xl font-semibold text-ink">{title}</h1>
    </div>
  );
}

