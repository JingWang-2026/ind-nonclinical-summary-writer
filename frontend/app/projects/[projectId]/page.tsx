"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";
import { ClipboardCheck, Database, FileText, FolderOpen, ShieldCheck, Table2 } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui";
import { api, type Project } from "@/lib/api";

export default function ProjectDetailPage() {
  const params = useParams<{ projectId: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getProject(params.projectId)
      .then(setProject)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load project"));
  }, [params.projectId]);

  return (
    <AppShell>
      {error ? <div className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}
      {!project ? (
        <div className="rounded-lg border border-border bg-panel p-6 text-sm text-muted">Loading project...</div>
      ) : (
        <div className="flex flex-col gap-6">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
            <div>
              <h1 className="text-2xl font-semibold text-ink">{project.project_name}</h1>
              <p className="mt-2 max-w-3xl text-sm leading-6 text-muted">
                {project.drug_name || "Unnamed drug"} for {project.indication || "unspecified indication"}.
                Route: {project.route || "not set"}. Region: {project.target_region || "not set"}.
              </p>
            </div>
            <Link href={`/projects/${project.id}/documents`}>
              <Button>
                <FolderOpen size={16} aria-hidden="true" />
                Open library
              </Button>
            </Link>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Metric icon={<FileText size={18} />} label="Uploaded documents" value={project.document_count} />
            <Metric icon={<Database size={18} />} label="Document chunks" value={project.chunk_count} />
            <Metric icon={<Table2 size={18} />} label="Extracted tables" value={project.table_count} />
            <Metric icon={<FolderOpen size={18} />} label="Language" value={project.language} />
          </div>

          <section className="rounded-lg border border-border bg-panel p-5">
            <h2 className="text-base font-semibold text-ink">Workflow</h2>
            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <StatusLine label="Project workspace" state="Ready" />
              <StatusLine label="File upload" state="Ready" />
              <StatusLine label="DOCX / PDF / XLSX parser" state="Ready" />
              <StatusLine label="Classification and evidence extraction" state="Ready" />
              <StatusLine label="CTD generation and QA" state="Ready" />
              <StatusLine label="Word export" state="Ready" />
            </div>
          </section>

          <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <WorkflowLink href={`/projects/${project.id}/documents`} icon={<FolderOpen size={17} />} label="Document Library" />
            <WorkflowLink href={`/projects/${project.id}/evidence`} icon={<ClipboardCheck size={17} />} label="Evidence Review" />
            <WorkflowLink href={`/projects/${project.id}/sections`} icon={<FileText size={17} />} label="CTD Editor" />
            <WorkflowLink href={`/projects/${project.id}/qa`} icon={<ShieldCheck size={17} />} label="QA Checker" />
          </section>
        </div>
      )}
    </AppShell>
  );
}

function WorkflowLink({ href, icon, label }: { href: string; icon: ReactNode; label: string }) {
  return (
    <Link href={href} className="flex items-center gap-3 rounded-lg border border-border bg-panel p-4 text-sm font-medium text-ink hover:bg-canvas">
      <span className="text-brand">{icon}</span>
      {label}
    </Link>
  );
}

function Metric({ icon, label, value }: { icon: ReactNode; label: string; value: string | number }) {
  return (
    <div className="rounded-lg border border-border bg-panel p-4">
      <div className="flex items-center justify-between text-muted">
        <span className="text-sm">{label}</span>
        {icon}
      </div>
      <div className="mt-3 text-2xl font-semibold text-ink">{value}</div>
    </div>
  );
}

function StatusLine({ label, state, muted = false }: { label: string; state: string; muted?: boolean }) {
  return (
    <div className="flex items-center justify-between rounded-md border border-border bg-canvas px-3 py-2 text-sm">
      <span className="text-ink">{label}</span>
      <span className={muted ? "text-muted" : "font-medium text-emerald-800"}>{state}</span>
    </div>
  );
}
