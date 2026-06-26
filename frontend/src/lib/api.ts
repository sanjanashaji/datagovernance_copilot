const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchApi<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let error = `API error: ${res.status}`;
    try {
      const body = await res.json();
      error = body.detail || error;
    } catch {
      error = (await res.text()) || error;
    }
    throw new Error(typeof error === "string" ? error : JSON.stringify(error));
  }
  return res.json();
}

export interface DataAsset {
  id: number;
  asset_id: string;
  name: string;
  asset_type: string;
  schema_name?: string;
  description?: string;
  owner_team?: string;
  purpose?: string;
  consumers: string[];
  tags: string[];
  columns: Array<{
    column_name: string;
    data_type?: string;
    is_pii: boolean;
    pii_type?: string;
  }>;
  metadata_json?: Record<string, unknown>;
}

export interface LineageData {
  root_id: string;
  nodes: Array<{ id: string; name: string; type: string; metadata?: Record<string, unknown> }>;
  edges: Array<{
    source: string;
    target: string;
    relationship?: string;
    source_name?: string;
    target_name?: string;
    metadata?: Record<string, unknown>;
  }>;
}

export interface QualityCheck {
  id: number;
  asset_id: string;
  asset_name: string;
  check_type: string;
  metric_name: string;
  expected_value?: number;
  actual_value?: number;
  status: string;
  checked_at: string;
}

export interface ChatResponse {
  session_id: string;
  response: string;
  agent_used?: string;
}

export interface Organization {
  org_id: string;
  name: string;
  industry?: string;
  description?: string;
  contact_email?: string;
}

export interface UploadResult {
  upload_id: string;
  asset: DataAsset;
  original_filename: string;
  file_format: string;
  row_count: number;
  column_count: number;
  pii_columns_found: number;
  quality_status: string;
  message: string;
}

export interface UploadListItem {
  upload_id: string;
  original_filename: string;
  file_format: string;
  row_count: number;
  column_count: number;
  status: string;
  asset_id?: string;
  asset_name?: string;
  uploaded_at: string;
}

export const api = {
  getHealth: () => fetchApi<{ status: string; services: Record<string, string> }>("/health"),
  getOrganization: () => fetchApi<Organization>("/organization"),
  updateOrganization: (data: Partial<Organization>) =>
    fetchApi<Organization>("/organization", { method: "PUT", body: JSON.stringify(data) }),
  listAssets: () => fetchApi<DataAsset[]>("/catalog/assets"),
  searchCatalog: (query: string) =>
    fetchApi<Array<{ asset_id: string; name: string; asset_type: string; score: number }>>(
      "/catalog/search",
      { method: "POST", body: JSON.stringify({ query, limit: 10 }) }
    ),
  getLineage: (assetId: string) => fetchApi<LineageData>(`/lineage/${assetId}`),
  getQualityChecks: () => fetchApi<QualityCheck[]>("/quality/checks"),
  getPIIAssets: () =>
    fetchApi<Array<{ asset_id: string; name: string; columns: DataAsset["columns"] }>>("/governance/pii"),
  getSupportedFormats: () =>
    fetchApi<{ formats: string[]; max_file_size_mb: number; description: string }>("/upload/formats"),
  listUploads: () => fetchApi<UploadListItem[]>("/upload/datasets"),
  uploadDataset: async (file: File, meta?: { owner_team?: string; purpose?: string; description?: string }) => {
    const form = new FormData();
    form.append("file", file);
    if (meta?.owner_team) form.append("owner_team", meta.owner_team);
    if (meta?.purpose) form.append("purpose", meta.purpose);
    if (meta?.description) form.append("description", meta.description);
    const res = await fetch(`${API_URL}/api/v1/upload/dataset`, { method: "POST", body: form });
    if (!res.ok) {
      let error = `Upload failed: ${res.status}`;
      try {
        const body = await res.json();
        error = body.detail || error;
      } catch {
        /* ignore */
      }
      throw new Error(error);
    }
    return res.json() as Promise<UploadResult>;
  },
  chat: (message: string, sessionId?: string) =>
    fetchApi<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({ message, session_id: sessionId }),
    }),
  analyzeImpact: (assetId: string, columnName: string) =>
    fetchApi<{
      risk_score: string;
      recommendation: string;
      impacted_assets: Array<{ name: string; asset_type: string; impact_reason: string }>;
    }>("/governance/impact", {
      method: "POST",
      body: JSON.stringify({ asset_id: assetId, column_name: columnName, change_type: "drop" }),
    }),
};
