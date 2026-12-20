/**
 * Typed API client for AnonShield Web backend.
 * All requests go to PUBLIC_API_URL (set via env at build time).
 */
import { PUBLIC_API_URL } from '$app/env/public';
import type { AnonymizationConfig } from '#lib/stores/config.js';

const BASE = PUBLIC_API_URL ?? '/api';

export interface EntityItem {
  id: string;
  label: string;
  example: string;
}

export interface EntityGroup {
  label: string;
  entities: EntityItem[];
}

export interface EntitiesResponse {
  groups: EntityGroup[];
  strategy: string;
  model: string;
}

export interface JobCreatedResponse {
  job_id: string;
  status: string;
  queue: string;
}

export interface JobStatus {
  status: 'queued' | 'running' | 'done' | 'error' | 'downloaded';
  progress?: number;
  /** Unix time when a worker took the job (absent while it waits in the queue). */
  started_at?: number;
  /** Queued while the worker loads the NER model (after a start), not behind another file. */
  warming?: boolean;
  eta_seconds?: number;
  output_size_bytes?: number;
  message?: string;
  result?: Record<string, unknown>;
}

export interface ProfileValidation {
  valid: boolean;
  entities_count?: number;
  patterns_count?: number;
  error?: string;
}

// ── Entity list ──────────────────────────────────────────────────────────────

export async function fetchEntities(
  strategy = 'filtered',
  model = 'Davlan/xlm-roberta-base-ner-hrl',
  lang = 'en'
): Promise<EntitiesResponse> {
  const url = `${BASE}/entities?strategy=${strategy}&model=${encodeURIComponent(model)}&lang=${lang}`;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`Failed to fetch entities: ${r.status}`);
  return r.json();
}

// ── Job lifecycle ─────────────────────────────────────────────────────────────

/** A request the server answered with an error status. */
export class HttpError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function createJob(
  file: File,
  opts: {
    key?: string;
    strategy?: string;
    lang?: string;
    model?: string;
    slug_length?: number;
    ner_score_threshold?: number;
    ner_aggregation_strategy?: string;
    entities?: string[];
    config?: string;
    ocr_engine?: string;
    ocr_preprocess?: string[];
    anonymization_config?: AnonymizationConfig | null;
  } = {}
): Promise<JobCreatedResponse> {
  const fd = new FormData();
  fd.append('file', file);
  if (opts.model) fd.append('model', opts.model);
  if (opts.slug_length !== undefined) fd.append('slug_length', String(opts.slug_length));
  if (opts.ner_score_threshold !== undefined) fd.append('ner_score_threshold', String(opts.ner_score_threshold));
  if (opts.ner_aggregation_strategy) fd.append('ner_aggregation_strategy', opts.ner_aggregation_strategy);
  if (opts.key)        fd.append('key', opts.key);
  if (opts.strategy)   fd.append('strategy', opts.strategy);
  if (opts.lang)       fd.append('lang', opts.lang);
  if (opts.entities !== undefined) fd.append('entities', JSON.stringify(opts.entities));
  if (opts.config)     fd.append('config', opts.config);
  if (opts.ocr_engine && opts.ocr_engine !== 'tesseract')
                       fd.append('ocr_engine', opts.ocr_engine);
  if (opts.ocr_preprocess && opts.ocr_preprocess.length > 0)
                       fd.append('ocr_preprocess', JSON.stringify(opts.ocr_preprocess));
  if (opts.anonymization_config) fd.append('fields', JSON.stringify(opts.anonymization_config));

  const r = await fetch(`${BASE}/jobs`, { method: 'POST', body: fd });
  if (r.status === 413) throw new Error('FILE_TOO_LARGE');
  if (r.status === 507) throw new Error('INSUFFICIENT_STORAGE');
  if (!r.ok) {
    const body = await r.json().catch(() => null);
    const detail = body?.detail;
    const message = typeof detail === 'string' ? detail
      : Array.isArray(detail) ? detail.map(e => `${e.loc?.slice(1).join('.')}: ${e.msg}`).join('; ')
      : r.status === 429 ? 'RATE_LIMITED'
      : 'START_FAILED';
    throw new Error(message);
  }
  return r.json();
}

export async function pollStatus(jobId: string): Promise<JobStatus> {
  const r = await fetch(`${BASE}/jobs/${jobId}/status`);
  if (!r.ok) throw new HttpError(r.status, `Status check failed: ${r.status}`);
  return r.json();
}

export function downloadUrl(jobId: string): string {
  return `${BASE}/jobs/${jobId}/download`;
}

export async function cancelJob(jobId: string): Promise<void> {
  await fetch(`${BASE}/jobs/${jobId}`, { method: 'DELETE' });
}

// ── Metrics ───────────────────────────────────────────────────────────────────

export async function fetchMetrics(): Promise<Record<string, unknown>> {
  const r = await fetch(`${BASE}/metrics`);
  if (!r.ok) throw new Error(`Metrics unavailable: ${r.status}`);
  return r.json();
}

// ── History (local version only) ─────────────────────────────────────────────

export type RunStatus = 'done' | 'error' | 'cancelled';

/** One anonymization the local instance ran. */
export interface HistoryRun {
  id: string;
  started_at: number;
  finished_at: number;
  status: RunStatus;
  error: string | null;
  filename: string | null;
  ext: string | null;
  input_bytes: number | null;
  output_name: string | null;
  output_bytes: number | null;
  output_available: boolean;
  strategy: string | null;
  lang: string | null;
  model: string | null;
  key_source: 'instance' | 'own' | 'none' | null;
  entity_count: number | null;
  entity_counts: Record<string, number> | null;
  files_processed: number | null;
  files_skipped: number | null;
  ms: number | null;
  /** Only in the detail of one run. */
  input_sha256?: string | null;
  output_sha256?: string | null;
  key_fingerprint?: string | null;
  settings?: Record<string, unknown> | null;
}

export interface HistoryPage {
  total: number;
  runs: HistoryRun[];
  options: { ext: string[]; strategy: string[] };
}

export interface HistorySummary {
  runs: number;
  done: number;
  errors: number;
  cancelled: number;
  input_bytes: number;
  entities: number;
  first_at: number | null;
  last_at: number | null;
  kept_files: number;
  kept_bytes: number;
  by_type: { entity: string; n: number }[];
  by_ext: { ext: string | null; n: number; entities: number }[];
  by_strategy: { strategy: string | null; n: number; entities: number }[];
}

export interface HistoryQuery {
  limit?: number;
  offset?: number;
  q?: string;
  status?: string;
  ext?: string;
  strategy?: string;
}

/** Whether this server keeps a history: the local version does, the hosted site does not. */
export async function historyEnabled(): Promise<boolean> {
  const r = await fetch(`${BASE}/config`);
  if (!r.ok) return false;
  return (await r.json()).history === true;
}

export async function fetchHistory(query: HistoryQuery = {}): Promise<HistoryPage> {
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(query)) if (v !== undefined && v !== '') params.set(k, String(v));
  const r = await fetch(`${BASE}/history?${params}`);
  if (!r.ok) throw new HttpError(r.status, `History unavailable: ${r.status}`);
  return r.json();
}

export async function fetchHistorySummary(): Promise<HistorySummary> {
  const r = await fetch(`${BASE}/history/summary`);
  if (!r.ok) throw new HttpError(r.status, `History unavailable: ${r.status}`);
  return r.json();
}

export async function fetchHistoryRun(id: string): Promise<HistoryRun> {
  const r = await fetch(`${BASE}/history/${id}`);
  if (!r.ok) throw new HttpError(r.status, `Run unavailable: ${r.status}`);
  return r.json();
}

export function historyDownloadUrl(id: string): string {
  return `${BASE}/history/${id}/download`;
}

export function historyExportUrl(): string {
  return `${BASE}/history/export.csv`;
}

// ── Profile validation ────────────────────────────────────────────────────────

export async function validateProfile(yaml: string): Promise<ProfileValidation> {
  const r = await fetch(`${BASE}/profiles/validate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content: yaml }),
  });
  if (!r.ok) throw new Error(`Validation request failed: ${r.status}`);
  return r.json();
}
