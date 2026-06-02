"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, Plus, Trash2 } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, EmptyState } from "@/components/ui";
import { api, type Project } from "@/lib/api";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function loadProjects() {
    setLoading(true);
    setError(null);
    try {
      setProjects(await api.listProjects());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProjects();
  }, []);

  async function deleteProject(projectId: string) {
    if (!confirm("Delete this project and its document metadata?")) return;
    await api.deleteProject(projectId);
    await loadProjects();
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-5">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-semibold tracking-normal text-ink">Projects</h1>
            <p className="mt-1 max-w-3xl text-sm leading-6 text-muted">
              Create an IND workspace, upload nonclinical source reports, and inspect parsing output before extraction.
            </p>
          </div>
          <Link href="/projects/new">
            <Button>
              <Plus size={16} aria-hidden="true" />
              Create project
            </Button>
          </Link>
        </div>

        {error ? <div className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}

        {loading ? (
          <div className="rounded-lg border border-border bg-panel p-6 text-sm text-muted">Loading projects...</div>
        ) : projects.length === 0 ? (
          <EmptyState title="No projects yet" body="Create a workspace with drug, indication, route, and language metadata." />
        ) : (
          <div className="overflow-hidden rounded-lg border border-border bg-panel">
            <table className="w-full border-collapse text-left text-sm">
              <thead className="bg-canvas text-xs font-semibold text-muted">
                <tr>
                  <th className="px-4 py-3">Project</th>
                  <th className="px-4 py-3">Drug</th>
                  <th className="px-4 py-3">Documents</th>
                  <th className="px-4 py-3">Parsed Items</th>
                  <th className="px-4 py-3">Language</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {projects.map((project) => (
                  <tr key={project.id} className="hover:bg-canvas/65">
                    <td className="px-4 py-3">
                      <Link href={`/projects/${project.id}`} className="font-medium text-ink hover:text-brand">
                        {project.project_name}
                      </Link>
                      <div className="mt-1 text-xs text-muted">{project.indication || "No indication set"}</div>
                    </td>
                    <td className="px-4 py-3 text-muted">{project.drug_name || "-"}</td>
                    <td className="px-4 py-3">{project.document_count}</td>
                    <td className="px-4 py-3 text-muted">
                      {project.chunk_count} chunks / {project.table_count} tables
                    </td>
                    <td className="px-4 py-3 text-muted">{project.language}</td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        <Link href={`/projects/${project.id}`}>
                          <Button variant="secondary" aria-label="Open project">
                            <ArrowRight size={16} aria-hidden="true" />
                          </Button>
                        </Link>
                        <Button variant="secondary" onClick={() => deleteProject(project.id)} aria-label="Delete project">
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

