import { apiFetch } from "./client";

export interface AuditEvent {
  id: string;
  created_at: string;
  actor_name: string | null;
  actor_email: string | null;
  entity_type: string;
  entity_id: string;
  entity_label: string | null;
  action: string;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
  ip_address: string | null;
}

export interface AuditPage {
  items: AuditEvent[];
  total: number;
}

export interface AuditFilters {
  entity_types: string[];
  actions: string[];
}

export interface AuditSearch {
  person?: string;
  entity_type?: string;
  action?: string;
  date_from?: string;
  date_to?: string;
  offset: number;
  limit: number;
}

export function searchAudit(search: AuditSearch) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(search)) {
    if (value !== undefined && value !== "") params.set(key, String(value));
  }
  return apiFetch<AuditPage>(`/audit?${params}`);
}

export function getAuditFilters() {
  return apiFetch<AuditFilters>("/audit/filters");
}
