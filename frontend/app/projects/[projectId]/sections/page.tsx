"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, RefreshCw, Save } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, EmptyState } from "@/components/ui";
import { api, API_BASE_URL, type GeneratedSection } from "@/lib/api";

export default function SectionsPage() {
  const params = useParams<{ projectId: string }>();
  const [sections, setSections] = useState<GeneratedSection[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selected = useMemo(() => sections.find((section) => section.id === selectedId) ?? sections[0], [sections, selectedId]);

  async function load() {
    const loaded = await api.listSections(params.projectId);
    setSections(loaded);
    if (!selectedId && loaded[0]) setSelectedId(loaded[0].id);
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : "Failed to load sections"));
  }, [params.projectId]);

  useEffect(() => {
    if (selected) setDraft(JSON.stringify(selected.content_json, null, 2));
  }, [selected?.id]);

  async function generate() {
    setBusy(true);
    setError(null);
    try {
      const generated = await api.generateSections(params.projectId);
      setSections(generated);
      setSelectedId(generated[0]?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await api.updateSection(selected.id, { content_json: JSON.parse(draft), status: "draft" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <Link href={`/projects/${params.projectId}/studies`} className="inline-flex items-center gap-1 text-sm text-muted hover:text-brand">
            <ArrowLeft size={15} aria-hidden="true" />
            Back to studies
          </Link>
          <h1 className="mt-2 text-2xl font-semibold text-ink">CTD Editor</h1>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={generate} disabled={busy}>
            <RefreshCw size={16} aria-hidden="true" />
            Generate sections
          </Button>
          <Button onClick={save} disabled={busy || !selected}>
            <Save size={16} aria-hidden="true" />
            Save JSON
          </Button>
        </div>
      </div>
      {error ? <div className="mt-4 rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}
      {sections.length === 0 ? (
        <div className="mt-5"><EmptyState title="No generated sections" body="Build StudyRecords, then generate CTD sections." /></div>
      ) : (
        <div className="mt-5 grid gap-4 lg:grid-cols-[280px_1fr_340px]">
          <aside className="rounded-lg border border-border bg-panel p-2">
            {sections.map((section) => (
              <button
                key={section.id}
                onClick={() => setSelectedId(section.id)}
                className={`focus-ring block w-full rounded-md px-3 py-2 text-left text-sm ${selected?.id === section.id ? "bg-brand text-white" : "hover:bg-canvas"}`}
              >
                {section.section_number} {section.section_title}
              </button>
            ))}
          </aside>
          <section className="rounded-lg border border-border bg-panel p-4">
            {selected ? <RenderedSection section={selected} /> : null}
          </section>
          <aside className="rounded-lg border border-border bg-panel p-4">
            <p className="text-sm font-semibold text-ink">Structured JSON</p>
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              className="focus-ring mt-3 h-[560px] w-full resize-none rounded-md border border-border bg-canvas p-3 font-mono text-xs leading-5 text-ink"
            />
          </aside>
        </div>
      )}
    </AppShell>
  );
}

function RenderedSection({ section }: { section: GeneratedSection }) {
  return (
    <div>
      <h2 className="text-xl font-semibold text-ink">{section.section_number} {section.section_title}</h2>
      <div className="mt-4 grid gap-4">
        {section.content_json.blocks.map((block, index) => {
          if (block.type === "heading") return <h3 key={index} className="text-base font-semibold text-ink">{String(block.content)}</h3>;
          if (block.type === "table") return <BlockTable key={index} content={block.content as { columns?: string[]; rows?: string[][] }} />;
          return (
            <p key={index} className="text-sm leading-6 text-ink">
              {String(block.content || "")}
              {Array.isArray(block.evidence_ids) && block.evidence_ids.length ? <span className="ml-2 text-xs text-muted">[{block.evidence_ids.length} evidence]</span> : null}
            </p>
          );
        })}
      </div>
    </div>
  );
}

function BlockTable({ content }: { content: { columns?: string[]; rows?: string[][] } }) {
  return (
    <div className="overflow-x-auto rounded-md border border-border">
      <table className="w-full min-w-[720px] text-left text-xs">
        <thead className="bg-canvas text-muted">
          <tr>{(content.columns || []).map((column) => <th key={column} className="px-3 py-2">{column}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-border">
          {(content.rows || []).map((row, rowIndex) => (
            <tr key={rowIndex}>{row.map((cell, cellIndex) => <td key={cellIndex} className="px-3 py-2">{cell}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

