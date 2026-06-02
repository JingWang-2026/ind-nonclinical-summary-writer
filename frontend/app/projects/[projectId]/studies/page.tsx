"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, RefreshCw } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, EmptyState, StatusBadge } from "@/components/ui";
import { api, type StudyRecord } from "@/lib/api";

export default function StudiesPage() {
  const params = useParams<{ projectId: string }>();
  const [studies, setStudies] = useState<StudyRecord[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setStudies(await api.listStudyRecords(params.projectId));
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : "Failed to load study records"));
  }, [params.projectId]);

  async function build() {
    setBusy(true);
    setError(null);
    try {
      setStudies(await api.buildStudyRecords(params.projectId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Build failed. Confirm evidence first.");
    } finally {
      setBusy(false);
    }
  }

  async function confirm(study: StudyRecord) {
    await api.updateStudyRecord(study.id, { review_status: "confirmed" });
    await load();
  }

  return (
    <AppShell>
      <div className="flex items-center justify-between gap-4">
        <div>
          <Link href={`/projects/${params.projectId}/evidence`} className="inline-flex items-center gap-1 text-sm text-muted hover:text-brand">
            <ArrowLeft size={15} aria-hidden="true" />
            Back to evidence
          </Link>
          <h1 className="mt-2 text-2xl font-semibold text-ink">Study Records</h1>
        </div>
        <Button onClick={build} disabled={busy}>
          <RefreshCw size={16} aria-hidden="true" />
          Build records
        </Button>
      </div>
      {error ? <div className="mt-4 rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}
      {studies.length === 0 ? (
        <div className="mt-5"><EmptyState title="No study records" body="Confirm extracted evidence, then build StudyRecords." /></div>
      ) : (
        <div className="mt-5 grid gap-4">
          {studies.map((study) => (
            <article key={study.id} className="rounded-lg border border-border bg-panel p-4">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                <div>
                  <h2 className="text-base font-semibold text-ink">{study.study_title || "Untitled study"}</h2>
                  <p className="mt-1 text-sm text-muted">{study.study_type || "unknown"} · {study.species || "species not set"} · {study.route || "route not set"}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={study.review_status} />
                  <Button variant="secondary" onClick={() => confirm(study)}>
                    <CheckCircle2 size={16} aria-hidden="true" />
                    Confirm
                  </Button>
                </div>
              </div>
              <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
                <Field label="Dose levels" value={(study.dose_levels || []).join(", ") || "-"} />
                <Field label="Duration" value={study.duration || "-"} />
                <Field label="Group size" value={study.group_size || "-"} />
                <Field label="NOAEL" value={study.noael || "-"} />
                <Field label="Endpoints" value={(study.endpoints || []).join(", ") || "-"} />
                <Field label="Key findings" value={(study.key_findings || []).join(", ") || "-"} />
              </dl>
            </article>
          ))}
        </div>
      )}
    </AppShell>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-border bg-canvas p-3">
      <dt className="text-xs font-medium text-muted">{label}</dt>
      <dd className="mt-1 text-ink">{value}</dd>
    </div>
  );
}

