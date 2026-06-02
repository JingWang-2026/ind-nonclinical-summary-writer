"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, Check, ShieldCheck } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, EmptyState, StatusBadge } from "@/components/ui";
import { api, type QaIssue } from "@/lib/api";

export default function QaPage() {
  const params = useParams<{ projectId: string }>();
  const [issues, setIssues] = useState<QaIssue[]>([]);
  const [busy, setBusy] = useState(false);

  async function load() {
    setIssues(await api.listQaIssues(params.projectId));
  }

  useEffect(() => {
    load();
  }, [params.projectId]);

  async function run() {
    setBusy(true);
    try {
      setIssues(await api.runQa(params.projectId));
    } finally {
      setBusy(false);
    }
  }

  async function close(issue: QaIssue) {
    await api.updateQaIssue(issue.id, "closed");
    await load();
  }

  return (
    <AppShell>
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <Link href={`/projects/${params.projectId}/sections`} className="inline-flex items-center gap-1 text-sm text-muted hover:text-brand">
            <ArrowLeft size={15} aria-hidden="true" />
            Back to CTD editor
          </Link>
          <h1 className="mt-2 text-2xl font-semibold text-ink">QA Checker</h1>
        </div>
        <Button onClick={run} disabled={busy}>
          <ShieldCheck size={16} aria-hidden="true" />
          Run QA
        </Button>
      </div>
      {issues.length === 0 ? (
        <div className="mt-5"><EmptyState title="No QA issues" body="Run QA after generating sections. A clean page means no rule-based issues are currently recorded." /></div>
      ) : (
        <div className="mt-5 overflow-x-auto rounded-lg border border-border bg-panel">
          <table className="w-full min-w-[960px] text-left text-sm">
            <thead className="bg-canvas text-xs font-semibold text-muted">
              <tr>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Issue Type</th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3">Suggestion</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {issues.map((issue) => (
                <tr key={issue.id} className="align-top">
                  <td className="px-4 py-3 font-medium text-ink">{issue.severity}</td>
                  <td className="px-4 py-3 text-muted">{issue.issue_type}</td>
                  <td className="px-4 py-3 text-muted">{issue.location || "-"}</td>
                  <td className="px-4 py-3 text-ink">{issue.description}</td>
                  <td className="px-4 py-3 text-muted">{issue.suggestion || "-"}</td>
                  <td className="px-4 py-3"><StatusBadge status={issue.status} /></td>
                  <td className="px-4 py-3 text-right">
                    <Button variant="secondary" onClick={() => close(issue)}>
                      <Check size={16} aria-hidden="true" />
                      Close
                    </Button>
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

