import { getApiEndpoint } from '../config/api';
import type { Strings } from './i18n';

export type AiMode = 'auto' | 'local' | 'gemini';
export type Engine = 'local' | 'local-low-confidence' | 'gemini';

export interface Routing {
  mode: AiMode;
  local_confidence: number;
  threshold: number;
  local_latency_ms: number;
  gemini_latency_ms?: number;
  gemini_available: boolean;
  reason: string;
  fallback_error?: string;
  local_error?: string;
}

export interface DiseasePrediction {
  id: string;
  name: string;
  name_hi: string;
  probability: number;
  specialist: string;
  /** Name / specialist in the requested language (English when not translated). */
  display_name?: string;
  specialist_display?: string;
}

export interface PredictResult {
  predictions: DiseasePrediction[];
  top_probability: number;
  margin: number;
  is_confident: boolean;
  needs_more_info: boolean;
  normalized_text: string;
  matched_symptoms: string[];
  /** matched_symptoms in the requested language (English when not translated). */
  matched_symptoms_display?: string[];
  detected_language: string;
  model: string;
  latency_ms: number;
  /** Texts in the requested language (English where a translation is missing); specialist_en = English title. */
  top_info: { name?: string; description: string; self_care: string[]; urgent_signs: string[]; specialist: string; specialist_en?: string };
  language?: string;
  red_flag: boolean;
  emergency_message?: string;
  /** Filled when needs_more_info: care advice for the recognised (common) symptoms — no disease is named. */
  symptom_care?: { key: string; name: string; care: string[]; medicines: string; caution: string; see_doctor_if: string }[];
  follow_up_questions?: string[];
}

export interface ChatResponse {
  reply: string;
  /** true when the online helper failed (busy / unreachable) and the client should offer "Try again". */
  retry?: boolean;
  /** why the online helper failed: busy | timeout | rate_limit | network | bad_model | auth | error */
  error_kind?: string;
  language: string;
  detected_language?: string;
  intent: string;
  confidence: number;
  red_flag: boolean;
  sources: string[];
  engine: Engine;
  routing: Routing;
  local_prediction?: PredictResult | null;
}

export interface BBox { id: string; page: number; x: number; y: number; width: number; height: number; label: string; confidence: number; type: string }

export interface Medicine {
  id: string; brandName: string; genericName: string; dosage: string; frequency: string; timing: string; duration: string;
  confidence: number; specialInstructions?: string; drugClass?: string; commonUse?: string; ocrText?: string; boundingBox?: BBox | null;
  /** English originals (present when the result is in another language) */
  frequency_en?: string; timing_en?: string; duration_en?: string; specialInstructions_en?: string; commonUse_en?: string;
}

export interface TestResult {
  id: string; name: string; value: string; numericValue: number | null; unit: string; referenceRange: string;
  referenceSource?: 'report' | 'standard'; status: 'NORMAL' | 'NEEDS_ATTENTION' | 'CRITICAL'; confidence: number;
  /** displayName / explanation are in the requested language; `name` stays the English test name. */
  displayName?: string; explanation_en?: string; referenceRange_en?: string;
  category?: string; explanation?: string; explanation_hi?: string; direction?: string; valueSuspect?: boolean; boundingBox?: BBox | null;
}

/** `text` is in the requested language (English where a translation is missing); textEn = English. */
export interface StandOut { level: 'normal' | 'attention' | 'critical'; text: string; textEn?: string; regionalText?: string }

export interface DocumentResult {
  document_type: string; document_type_label: string; document_type_label_en?: string; document_type_confidence: number;
  is_prescription: boolean; is_lab_report: boolean;
  patient_info: { name?: string; age?: string; gender?: string; gender_en?: string; date?: string };
  doctor_info: { doctorName?: string | null; clinicName?: string | null; date?: string | null };
  medicines: Medicine[]; test_results: TestResult[]; important_instructions: string[];
  overall_summary: { plainLanguageOverview: string; withinRangeCount: number; needsAttentionCount: number; importantCount: number; whatStandsOut: StandOut[]; safetyAlert?: string | null };
  doctor_questions: string[]; raw_ocr_text: string; confidence_score: number; is_low_confidence: boolean;
  detected_conditions?: string[]; ocr_meta?: { mean_confidence: number; word_count: number; pages: number; source: string; latency_ms: number };
  engine: Engine; routing: Routing;
}

export interface HealthStatus {
  status: string; architecture: string; local_models: Record<string, { loaded: boolean; load_ms?: number; error?: string }>;
  ocr_engine: string | null; gemini_key_configured: boolean; model: string | null;
  thresholds: { chat: number; document: number }; message: string;
}

export interface ModelRow {
  model: string; accuracy: number; precision: number; recall: number; f1: number; train_seconds: number;
  inference_ms_per_sample: number; accuracy_by_source: Record<string, number>; accuracy_by_language: Record<string, number>;
}

export interface Metrics {
  disease?: {
    task: string; dataset: { rows: number; train: number; test: number; classes: number; by_source: Record<string, number>; by_language: Record<string, number>; split: string };
    comparison: ModelRow[]; selected_model: string; labels: string[];
    per_class: Record<string, { precision: number; recall: number; 'f1-score': number; support: number }>;
    confusion_matrix: number[][]; confidence_buckets: { range: string; n: number; accuracy: number }[]; notes: string[]; trained_at: string;
  };
  intent?: { accuracy: number; samples: number; note: string };
  medquad?: { qa_pairs: number; focuses: number; eval_questions: number; focus_match_top1: number; focus_match_top3: number; focus_match_top5: number };
  ocr?: {
    prescription_printed: { samples: number; medicine_recall: number; medicine_precision: number; dosage_accuracy: number; frequency_accuracy: number };
    lab_report_printed: { samples: number; tests_total: number; test_detection_recall: number; value_accuracy: number; status_accuracy: number };
    note: string;
  };
  /** CBC anemia-pattern model — used only as a non-diagnostic note on lab reports */
  anemia?: TabularMetrics & {
    comparison: Record<string, Record<string, TabularRun>>;   // feature set -> model -> scores
    classes: Record<string, string>;
    patient_note: { class: string; threshold: number | null; precision: number | null; recall: number; shown_for: number };
  };
  /** RESEARCH ONLY — never used for patient predictions */
  cancer?: TabularMetrics & { comparison: Record<string, TabularRun>; research_only: boolean; note: string };
}

export interface TabularRun {
  accuracy: number; precision: number; recall: number; f1: number; train_seconds: number; cv_macro_f1_train?: number;
}
export interface ClassScores { precision: number; recall: number; 'f1-score': number; support: number }
export interface TabularMetrics {
  task: string;
  dataset: {
    name: string; source: string; licence: string; rows_raw: number; rows: number; train: number; test: number; split: string;
    missing_values: number; duplicate_rows_removed: number; class_balance: Record<string, number>;
    identical_feature_rows_in_train_and_test: number; same_features_different_label_rows: number;
  };
  leakage: { finding: string; single_column_macro_f1: Record<string, number>; label_revealing_columns?: string[] };
  selected: {
    model: string; feature_set?: string; selected_by: string; feature_importance?: Record<string, number> | null;
    test: TabularRun & { per_class: Record<string, ClassScores | number>; confusion_matrix: number[][] };
  };
}

export interface SystemStats {
  uptime_s: number;
  modules: Record<string, { total: number; local?: number; gemini?: number; fallback_attempts?: number; local_share: number | null; avg_latency_ms: Record<string, number> }>;
}

export interface DiseaseInfo { id: string; name: string; name_hi: string; display_name?: string; specialist: string; specialist_display?: string; public_dataset: boolean }

/** Health check-up: a body area with the symptoms to tick (`key` = English phrase sent back, `label` = translated). */
export interface CheckupArea { area: string; symptoms: { key: string; label: string }[] }
export type UrgencyLevel = 'emergency' | 'doctor' | 'home';
/** Urgency from simple conservative rules (not the ML model). `message` = emergency message in the chosen language. */
export interface UrgencyResult { level: UrgencyLevel; reasons: string[]; call: string[]; message: string; advice?: string | null }
export interface UrgencyRequest {
  symptoms: string[]; text: string; days: number | null; severity: string | null; age_group: string | null;
  red_flags: Record<string, boolean>; condition: string | null; language: string;
}
export interface DietGuide { id: string; name: string; tips: string[]; language: string }
export interface Specialist { key: string; label: string; maps_url: string }
/** Suggested reminder times for one medicine (never a dose). */
export interface ReminderSuggestion { name: string; frequency: string; times: string[]; as_needed: boolean; weekly: boolean; once: boolean; known: boolean }
/** A saved prescription / lab report shown again in the current language. */
export interface RenderedRecord {
  type: 'prescription' | 'report'; document_type_label: string; medicines?: Medicine[]; test_results?: TestResult[];
  overall_summary: Partial<DocumentResult['overall_summary']>; doctor_questions: string[]; language: string;
}
/** Medicine search result: names as printed (never translated), use / caution in the chosen language, never a dose. */
export interface MedicineResult { generic: string; brands: string[]; matched: string; score: number; use: string; caution: string }

/** What kind of problem happened — screens turn this into a plain, translated message. */
export type ErrorKind = 'network' | 'timeout' | 'badFile' | 'tooLarge' | 'unavailable' | 'generic';

export class ApiError extends Error {
  status: number;
  kind: ErrorKind;
  /** Technical detail for developers (console / admin only — never shown to patients). */
  detail: string;
  constructor(kind: ErrorKind, status: number, detail = '') {
    super(detail || kind);
    this.kind = kind;
    this.status = status;
    this.detail = detail;
  }
}

function kindForStatus(status: number): ErrorKind {
  if (status === 413) return 'tooLarge';
  if (status === 400 || status === 415) return 'badFile';
  if (status === 503) return 'unavailable';
  return 'generic';
}

async function request<T>(path: string, init?: RequestInit, timeoutMs = 60000): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(getApiEndpoint(path), {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
      signal: ctrl.signal,
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try { const j = await res.json(); if (j?.detail) detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail); } catch { /* not json */ }
      throw new ApiError(kindForStatus(res.status), res.status, detail);
    }
    return (await res.json()) as T;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    if ((e as Error).name === 'AbortError') throw new ApiError('timeout', 0, 'request timed out');
    throw new ApiError('network', 0, (e as Error).message);
  } finally {
    clearTimeout(timer);
  }
}

/** Plain-language message for any error, in the user's language. */
export function errorText(e: unknown, t: Strings): string {
  const kind: ErrorKind = e instanceof ApiError ? e.kind : 'generic';
  if (e instanceof ApiError && e.detail) console.warn('[api]', e.status, e.detail);
  return {
    network: t.errNetwork, timeout: t.errTimeout, badFile: t.errBadFile,
    tooLarge: t.errTooLarge, unavailable: t.errUnavailable, generic: t.errGeneric,
  }[kind];
}

const post = <T,>(path: string, body: unknown, timeout?: number) => request<T>(path, { method: 'POST', body: JSON.stringify(body) }, timeout);

export const api = {
  status: () => request<HealthStatus>('/api/health/status', undefined, 8000),
  metrics: () => request<Metrics>('/api/ml/metrics'),
  stats: () => request<SystemStats>('/api/system/stats', undefined, 8000),
  /** display_name / specialist_display come back in `language` (English when not translated). */
  diseases: (language = 'en') => request<DiseaseInfo[]>(`/api/ml/diseases?language=${encodeURIComponent(language)}`),
  predict: (symptoms: string, language: string, top_k = 5) => post<PredictResult>('/api/ml/predict-disease', { symptoms, language, top_k }, 15000),
  /** `language` = app interface language; `reply_language` = chat language chosen in the assistant ('auto' or a code). */
  chat: (message: string, language: string, conversation_id: string, mode: AiMode, reply_language?: string) =>
    post<ChatResponse>('/api/health/chat', { message, language, conversation_id, mode, ...(reply_language ? { reply_language } : {}) }, 45000),
  analyzeDocument: (base64_image: string, mime_type: string, language: string, document_hint: string, mode: AiMode) =>
    post<DocumentResult>('/api/health/analyze-document', { base64_image, mime_type, language, document_hint, mode }, 90000),
  checkupSymptoms: (language: string) =>
    request<{ language: string; areas: CheckupArea[] }>(`/api/checkup/symptoms?language=${encodeURIComponent(language)}`, undefined, 15000),
  urgency: (body: UrgencyRequest) => post<UrgencyResult>('/api/checkup/urgency', body, 15000),
  dietConditions: (language: string) =>
    request<{ language: string; conditions: { id: string; name: string }[] }>(`/api/guides/diet?language=${encodeURIComponent(language)}`, undefined, 15000),
  dietGuide: (id: string, language: string) =>
    request<DietGuide>(`/api/guides/diet/${encodeURIComponent(id)}?language=${encodeURIComponent(language)}`, undefined, 15000),
  specialists: (language: string) =>
    request<{ language: string; specialists: Specialist[] }>(`/api/specialists?language=${encodeURIComponent(language)}`, undefined, 15000),
  reminderSuggest: (medicines: { name: string; frequency: string }[]) =>
    post<{ suggestions: ReminderSuggestion[] }>('/api/reminders/suggest', { medicines }, 15000),
  renderRecord: (type: 'prescription' | 'report', data: unknown, language: string) =>
    post<RenderedRecord>('/api/records/render', { type, data, language }, 15000),
  /** Home page quick checks (educational): bp | sugar | bmi -> a category key. Impossible values -> ApiError 422 (see invalidFields). */
  quickCheck: (kind: QuickCheckKind, body: QuickCheckInput) => post<QuickCheckResult>(`/api/quick-checks/${kind}`, body, 15000),
  searchMedicines: (q: string, language: string) =>
    request<{ query: string; language: string; results: MedicineResult[] }>(
      `/api/medicines/search?q=${encodeURIComponent(q)}&language=${encodeURIComponent(language)}`, undefined, 15000),
};

export type QuickCheckKind = 'bp' | 'sugar' | 'bmi';
export interface QuickCheckInput {
  systolic?: number; diastolic?: number; value?: number; timing?: 'fasting' | 'after_meal'; height_cm?: number; weight_kg?: number;
}
export interface QuickCheckResult {
  check: QuickCheckKind;
  /** bp: normal | elevated | high_stage_1 | high_stage_2 | urgent · sugar: low | normal | above_normal | high ·
   *  bmi: underweight | normal | overweight | obese */
  category: string;
  urgent?: boolean;
  bmi?: number;
}

/** The fields a quick check rejected, with their allowed [min, max] ('order' = top BP number not larger,
 *  'together' = height and weight do not fit together), or null. */
export function invalidFields(e: unknown): Record<string, (number | string)[]> | null {
  if (!(e instanceof ApiError) || e.status !== 422) return null;
  try {
    const d = JSON.parse(e.detail);
    return d?.error === 'invalid' && d.fields ? d.fields : {};
  } catch {
    return {}; // e.g. a number field sent as text — still the user's input
  }
}

export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => { const s = String(r.result); const b = s.split(',')[1]; if (b) resolve(b); else reject(new Error('Could not read file')); };
    r.onerror = () => reject(r.error);
    r.readAsDataURL(file);
  });
}

export const pct = (v: number, digits = 0) => `${(v * 100).toFixed(digits)}%`;

/** First specialist to see ("Pulmonologist / General Physician" -> "Pulmonologist"); the key used by Find a specialist. */
export const firstSpecialist = (s?: string | null) => (s ?? '').split('/')[0].trim() || 'General Physician';

// ---------------------------------------------------------------------------------------------------------------
// Voice (used only when the device has no voice / speech recognition for the language)
// ---------------------------------------------------------------------------------------------------------------
/** Why online voice failed, in plain categories the screens turn into a translated message. */
export type VoiceFailure = 'busy' | 'unreachable' | 'unavailable' | 'offline';

export class VoiceError extends Error {
  failure: VoiceFailure;
  retry: boolean;
  constructor(failure: VoiceFailure, retry = false) {
    super(failure);
    this.failure = failure;
    this.retry = retry;
  }
}

function voiceFailure(kind?: string): VoiceFailure {
  if (kind === 'busy' || kind === 'timeout' || kind === 'rate_limit') return 'busy';
  if (kind === 'network') return 'unreachable';
  return 'unavailable'; // unsupported language, no online helper configured, other server problems
}

async function voiceFetch(path: string, body: unknown, signal?: AbortSignal, timeoutMs = 15000): Promise<Response> {
  if (typeof navigator !== 'undefined' && !navigator.onLine) throw new VoiceError('offline');
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  signal?.addEventListener('abort', () => ctrl.abort());
  try {
    const res = await fetch(getApiEndpoint(path), {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: ctrl.signal,
    });
    if (!res.ok) {
      let j: { error_kind?: string; retry?: boolean } = {};
      try { j = await res.json(); } catch { /* not json */ }
      throw new VoiceError(voiceFailure(j.error_kind), !!j.retry);
    }
    return res;
  } catch (e) {
    if (e instanceof VoiceError) throw e;
    if (signal?.aborted) throw e; // stopped by the user
    if ((e as Error).name === 'AbortError') throw new VoiceError('busy', true); // took too long
    throw new VoiceError(typeof navigator !== 'undefined' && !navigator.onLine ? 'offline' : 'unreachable', true);
  } finally {
    clearTimeout(timer);
  }
}

export const voiceApi = {
  /** WAV audio of `text` read aloud in `language` (Gemini; only the first ~600 characters, cached on the server). */
  speak: async (text: string, language: string, signal?: AbortSignal): Promise<Blob> =>
    (await voiceFetch('/api/voice/speak', { text, language }, signal)).blob(),
  /** Text of a recording (Gemini). The server never stores the recording. */
  transcribe: async (audio: string, mime_type: string, language: string, signal?: AbortSignal): Promise<{ text: string }> =>
    (await voiceFetch('/api/voice/transcribe', { audio, mime_type, language }, signal, 20000)).json(),
};
