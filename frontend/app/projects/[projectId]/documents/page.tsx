"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Brain, FileSearch, FileUp, RefreshCw, Trash2 } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, EmptyState, StatusBadge } from "@/components/ui";
import { api, type DocumentRecord, type Project } from "@/lib/api";

export default function DocumentsPage() {
  const params = useParams<{ projectId: string }>();
  const inputRef = useRef<HTMLInputElement>(null);
  const [project, setProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setError(null);
    const [projectData, documentData] = await Promise.all([api.getProject(params.projectId), api.listDocuments(params.projectId)]);
    setProject(projectData);
    setDocuments(documentData);
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : "Failed to load documents"));
  }, [params.projectId]);

  async function upload(files: FileList | null) {
    if (!files?.length) return;
    setBusy(true);
    setError(null);
    try {
      for (const file of Array.from(files)) {
        await api.uploadDocument(params.projectId, file);
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  async function parse(documentId: string) {
    setBusy(true);
    setError(null);
    try {
      await api.parseDocument(documentId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Parse failed");
    } finally {
      setBusy(false);
    }
  }

  async function classify(documentId: string) {
    setBusy(true);
    setError(null);
    try {
      await api.classifyDocument(documentId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Classification failed");
    } finally {
      setBusy(false);
    }
  }

  async function extract(documentId: string) {
    setBusy(true);
    setError(null);
    try {
      await api.extractEvidence(documentId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evidence extraction failed");
    } finally {
      setBusy(false);
    }
  }

  async function remove(documentId: string) {
    if (!confirm("Delete this source file and metadata?")) return;
    await api.deleteDocument(documentId);
    await load();
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-5">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <Link href={`/projects/${params.projectId}`} className="mb-2 inline-flex items-center gap-1 text-sm text-muted hover:text-brand">
              <ArrowLeft size={15} aria-hidden="true" />
              Back to project
            </Link>
            <h1 className="text-2xl font-semibold text-ink">Document library</h1>
            <p className="mt-1 text-sm leading-6 text-muted">{project ? project.project_name : "Loading project"} source reports and parser output.</p>
          </div>
          <div className="flex gap-2">
            <input ref={inputRef} type="file" multiple accept=".docx,.pdf,.xlsx" className="hidden" onChange={(event) => upload(event.target.files)} />
            <Button variant="secondary" onClick={() => load()} disabled={busy}>
              <RefreshCw size={16} aria-hidden="true" />
              Refresh
            </Button>
            <Button onClick={() => inputRef.current?.click()} disabled={busy}>
              <FileUp size={16} aria-hidden="true" />
              Upload files
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 text-sm">
          <Link href={`/projects/${params.projectId}/evidence`} className="rounded-md border border-border bg-panel px-3 py-2 hover:bg-canvas">
            Evidence Review
          </Link>
          <Link href={`/projects/${params.projectId}/studies`} className="rounded-md border border-border bg-panel px-3 py-2 hover:bg-canvas">
            Study Records
          </Link>
          <Link href={`/projects/${params.projectId}/sections`} className="rounded-md border border-border bg-panel px-3 py-2 hover:bg-canvas">
            CTD Editor
          </Link>
          <Link href={`/projects/${params.projectId}/qa`} className="rounded-md border border-border bg-panel px-3 py-2 hover:bg-canvas">
            QA
          </Link>
          <Link href={`/projects/${params.projectId}/export`} className="rounded-md border border-border bg-panel px-3 py-2 hover:bg-canvas">
            Export
          </Link>
        </div>

        <div className="rounded-lg border border-border bg-panel p-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-semibold text-ink">Supported source formats</p>
              <p className="mt-1 text-sm text-muted">DOCX paragraphs and tables, PDF text and basic tables, XLSX sheet tables.</p>
            </div>
            <p className="text-sm text-muted">Max upload size follows backend config.</p>
          </div>
        </div>

        {error ? <div className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}

        {documents.length === 0 ? (
          <EmptyState title="No source documents" body="Upload nonclinical reports to create chunks and table records for later evidence extraction." />
        ) : (
          <div className="overflow-x-auto rounded-lg border border-border bg-panel">
            <table className="w-full min-w-[920px] border-collapse text-left text-sm">
              <thead className="bg-canvas text-xs font-semibold text-muted">
                <tr>
                  <th className="px-4 py-3">File Name</th>
                  <th className="px-4 py-3">File Type</th>
                  <th className="px-4 py-3">Document Type</th>
                  <th className="px-4 py-3">CTD Mapping</th>
                  <th className="px-4 py-3">Parse Status</th>
                  <th className="px-4 py-3">Parsed Output</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {documents.map((document) => (
                  <tr key={document.id} className="align-top hover:bg-canvas/65">
                    <td className="px-4 py-3">
                      <div className="font-medium text-ink">{document.file_name}</div>
                      {document.parse_error ? <div className="mt-1 max-w-md text-xs text-red-700">{document.parse_error}</div> : null}
                    </td>
                    <td className="px-4 py-3 text-muted">{document.file_type}</td>
                    <td className="px-4 py-3 text-muted">{document.document_type || "pending classification"}</td>
                    <td className="px-4 py-3 text-muted">{document.document_type ? "2.4 / 2.6 mapped" : "pending"}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={document.parse_status} />
                    </td>
                    <td className="px-4 py-3 text-muted">
                      {document.chunk_count} chunks / {document.table_count} tables
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        <Button variant="secondary" onClick={() => parse(document.id)} disabled={busy || document.parse_status === "parsing"}>
                          <RefreshCw size={16} aria-hidden="true" />
                          Parse
                        </Button>
                        <Button variant="secondary" onClick={() => classify(document.id)} disabled={busy || document.chunk_count === 0}>
                          <Brain size={16} aria-hidden="true" />
                          Classify
                        </Button>
                        <Button variant="secondary" onClick={() => extract(document.id)} disabled={busy || !document.document_type}>
                          <FileSearch size={16} aria-hidden="true" />
                          Extract
                        </Button>
                        <Button variant="secondary" onClick={() => remove(document.id)} aria-label="Delete document" disabled={busy}>
                          <Trash2 size={16} aria-hidden="true" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
