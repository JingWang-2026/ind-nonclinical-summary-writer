export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type Project = {
  id: string;
  project_name: string;
  drug_name?: string | null;
  indication?: string | null;
  drug_type?: string | null;
  route?: string | null;
  dosage_form?: string | null;
  target_region?: string | null;
  language: string;
  created_at: string;
  updated_at: string;
  document_count: number;
  chunk_count: number;
  table_count: number;
};

export type DocumentRecord = {
  id: string;
  project_id: string;
  file_name: string;
  file_type: string;
  storage_path: string;
  document_type?: string | null;
  parse_status: string;
  classification_confidence?: number | null;
  parse_error?: string | null;
  created_at: string;
  updated_at: string;
  chunk_count: number;
  table_count: number;
};

export type EvidenceRecord = {
  id: string;
  project_id: string;
  document_id: string;
  source_type: string;
  source_id?: string | null;
  page?: number | null;
  field_name: string;
  field_value: string;
  unit?: string | null;
  raw_text?: string | null;
  confidence?: number | null;
  status: string;
};

export type StudyRecord = {
  id: string;
  project_id: string;
  document_id: string;
  study_title?: string | null;
  study_type?: string | null;
  species?: string | null;
  strain?: string | null;
  route?: string | null;
  dose_levels?: string[] | null;
  duration?: string | null;
  recovery_period?: string | null;
  group_size?: string | null;
  endpoints?: string[] | null;
  key_findings?: string[] | null;
  noael?: string | null;
  hnstd?: string | null;
  mtd?: string | null;
  exposure_parameters?: Record<string, string | null> | null;
  evidence_ids?: string[] | null;
  review_status: string;
};

export type GeneratedSection = {
  id: string;
  project_id: string;
  section_number: string;
  section_title: string;
  content_json: {
    section_number: string;
    section_title: string;
    blocks: Array<Record<string, unknown>>;
  };
  status: string;
  version: number;
};

export type QaIssue = {
  id: string;
  project_id: string;
  issue_type: string;
  severity: string;
  location?: string | null;
  description: string;
  suggestion?: string | null;
  evidence_ids?: string[] | null;
  status: string;
};

export type ProjectPayload = {
  project_name: string;
  drug_name?: string;
  indication?: string;
  drug_type?: string;
  route?: string;
  dosage_form?: string;
  target_region?: string;
  language?: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...init?.headers
    },
    cache: "no-store"
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  listProjects: () => request<Project[]>("/api/projects"),
  createProject: (payload: ProjectPayload) =>
    request<Project>("/api/projects", { method: "POST", body: JSON.stringify(payload) }),
  getProject: (projectId: string) => request<Project>(`/api/projects/${projectId}`),
  deleteProject: (projectId: string) => request<void>(`/api/projects/${projectId}`, { method: "DELETE" }),
  listDocuments: (projectId: string) => request<DocumentRecord[]>(`/api/projects/${projectId}/documents`),
  uploadDocument: (projectId: string, file: File) => {
    const data = new FormData();
    data.append("file", file);
    return request<DocumentRecord>(`/api/projects/${projectId}/documents`, { method: "POST", body: data });
  },
  parseDocument: (documentId: string) =>
    request<{ task_id: string; status: string }>(`/api/documents/${documentId}/parse`, { method: "POST" }),
  deleteDocument: (documentId: string) => request<void>(`/api/documents/${documentId}`, { method: "DELETE" }),
  classifyDocument: (documentId: string) =>
    request<{ document_type: string; confidence: number; ctd_sections: string[]; rationale: string }>(`/api/documents/${documentId}/classify`, { method: "POST" }),
  updateClassification: (documentId: string, document_type: string) =>
    request<{ document_type: string; confidence: number; ctd_sections: string[]; rationale: string }>(`/api/documents/${documentId}/classification`, {
      method: "PATCH",
      body: JSON.stringify({ document_type })
    }),
  extractEvidence: (documentId: string) => request<EvidenceRecord[]>(`/api/documents/${documentId}/extract`, { method: "POST" }),
  listEvidence: (projectId: string) => request<EvidenceRecord[]>(`/api/projects/${projectId}/evidence`),
  updateEvidence: (evidenceId: string, payload: Partial<EvidenceRecord>) =>
    request<EvidenceRecord>(`/api/evidence/${evidenceId}`, { method: "PATCH", body: JSON.stringify(payload) }),
  confirmAllEvidence: (projectId: string) => request<EvidenceRecord[]>(`/api/projects/${projectId}/evidence/confirm-all`, { method: "POST" }),
  buildStudyRecords: (projectId: string) => request<StudyRecord[]>(`/api/projects/${projectId}/study-records/build`, { method: "POST" }),
  listStudyRecords: (projectId: string) => request<StudyRecord[]>(`/api/projects/${projectId}/study-records`),
  updateStudyRecord: (studyId: string, payload: Partial<StudyRecord>) =>
    request<StudyRecord>(`/api/study-records/${studyId}`, { method: "PATCH", body: JSON.stringify(payload) }),
  generateSections: (projectId: string) => request<GeneratedSection[]>(`/api/projects/${projectId}/sections/generate`, { method: "POST" }),
  listSections: (projectId: string) => request<GeneratedSection[]>(`/api/projects/${projectId}/sections`),
  updateSection: (sectionId: string, payload: Partial<GeneratedSection>) =>
    request<GeneratedSection>(`/api/sections/${sectionId}`, { method: "PATCH", body: JSON.stringify(payload) }),
  runQa: (projectId: string) => request<QaIssue[]>(`/api/projects/${projectId}/qa/run`, { method: "POST" }),
  listQaIssues: (projectId: string) => request<QaIssue[]>(`/api/projects/${projectId}/qa/issues`),
  updateQaIssue: (issueId: string, statusValue: string) =>
    request<QaIssue>(`/api/qa/issues/${issueId}`, { method: "PATCH", body: JSON.stringify({ status: statusValue }) }),
  exportDocx: (projectId: string, mode: string) =>
    request<{ export_id: string; file_name: string; download_url: string }>(`/api/projects/${projectId}/export/docx`, {
      method: "POST",
      body: JSON.stringify({ mode })
    })
};
