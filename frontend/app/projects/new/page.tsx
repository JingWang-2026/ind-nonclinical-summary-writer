"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Save } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { Button, Field, Input, Select } from "@/components/ui";
import { api, type ProjectPayload } from "@/lib/api";

export default function NewProjectPage() {
  const router = useRouter();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<ProjectPayload>({
    project_name: "",
    drug_name: "",
    indication: "",
    drug_type: "small molecule",
    route: "",
    dosage_form: "",
    target_region: "NMPA",
    language: "zh-CN"
  });

  function update(key: keyof ProjectPayload, value: string) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const project = await api.createProject(form);
      router.push(`/projects/${project.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell>
      <div className="max-w-4xl">
        <h1 className="text-2xl font-semibold text-ink">Create project</h1>
        <p className="mt-1 text-sm leading-6 text-muted">Capture the minimum project metadata needed for document mapping and later CTD generation.</p>

        <form onSubmit={submit} className="mt-6 rounded-lg border border-border bg-panel p-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Project name">
              <Input required value={form.project_name} onChange={(event) => update("project_name", event.target.value)} placeholder="ABC-001 IND" />
            </Field>
            <Field label="Drug name">
              <Input value={form.drug_name} onChange={(event) => update("drug_name", event.target.value)} placeholder="ABC-001" />
            </Field>
            <Field label="Indication">
              <Input value={form.indication} onChange={(event) => update("indication", event.target.value)} placeholder="advanced solid tumors" />
            </Field>
            <Field label="Drug type">
              <Select value={form.drug_type} onChange={(event) => update("drug_type", event.target.value)}>
                <option value="small molecule">small molecule</option>
                <option value="biologic">biologic</option>
                <option value="cell therapy">cell therapy</option>
                <option value="gene therapy">gene therapy</option>
                <option value="other">other</option>
              </Select>
            </Field>
            <Field label="Route">
              <Input value={form.route} onChange={(event) => update("route", event.target.value)} placeholder="oral" />
            </Field>
            <Field label="Dosage form">
              <Input value={form.dosage_form} onChange={(event) => update("dosage_form", event.target.value)} placeholder="tablet" />
            </Field>
            <Field label="Target region">
              <Select value={form.target_region} onChange={(event) => update("target_region", event.target.value)}>
                <option value="NMPA">NMPA</option>
                <option value="FDA">FDA</option>
                <option value="EMA">EMA</option>
              </Select>
            </Field>
            <Field label="Language">
              <Select value={form.language} onChange={(event) => update("language", event.target.value)}>
                <option value="zh-CN">中文</option>
                <option value="en-US">English</option>
                <option value="bilingual">中英双语</option>
              </Select>
            </Field>
          </div>

          {error ? <div className="mt-4 rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div> : null}

          <div className="mt-5 flex justify-end">
            <Button disabled={saving}>
              <Save size={16} aria-hidden="true" />
              {saving ? "Saving..." : "Save project"}
            </Button>
          </div>
        </form>
      </div>
    </AppShell>
  );
}
