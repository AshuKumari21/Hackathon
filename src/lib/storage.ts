import { migrateReminder, type StoredReminder, type TimingCode } from './reminderText';

/**
 * The user's own data — saved health records and medicine reminders.
 *
 * There is no account or database yet, so everything is kept ONLY in this browser (localStorage) on this device.
 * All pages go through this module, and its functions are async, so it can later be switched to a backend API
 * without changing the pages. Never store images or recordings here — only the readable result.
 */

export type RecordType = 'prescription' | 'report' | 'checkup';

/** A saved record. `data` is language-neutral, so it can be shown again in any app language. */
export interface SavedRecord {
  id: string;
  type: RecordType;
  createdAt: string; // ISO date-time
  data: RecordData;
}

export interface SavedTest {
  name: string; value: string; numericValue: number | null; unit: string; referenceRange: string;
  referenceRange_en?: string; status: string; direction?: string; explanation_en?: string; explanation?: string;
}
export interface SavedMedicine {
  brandName: string; genericName: string; dosage: string; frequency: string; timing: string; duration: string;
  frequency_en?: string; timing_en?: string; duration_en?: string; specialInstructions?: string; specialInstructions_en?: string;
  commonUse?: string; commonUse_en?: string;
}
export interface RecordData {
  // lab report
  label_en?: string;
  tests?: SavedTest[];
  // prescription
  medicines?: SavedMedicine[];
  // lab report: the patient's sex / age as printed (English), so the anemia pattern note can be shown again
  patientSex?: string | null;
  patientAge?: string | null;
  // both documents
  doctorName?: string | null;
  clinicName?: string | null;
  documentDate?: string | null;
  // health check-up (the answers — the result is worked out again when the record is opened)
  symptoms?: string[];
  symptomLabels?: string[];
  text?: string;
  days?: number | null;
  severity?: string | null;
  age_group?: string | null;
  red_flags?: Record<string, boolean>;
  condition?: string | null;
  urgency?: string;
}

/**
 * A medicine reminder the user set — never a dose we made up. `dosage` is the strength exactly as printed on the
 * prescription, `timing` is a language-neutral code shown in the current app language, and `note` is only what the
 * user typed.
 */
export interface Reminder {
  id: string;
  medicine: string;
  dosage: string;               // as printed, e.g. "625 mg" ('' if none)
  timing: TimingCode | null;    // before_food | after_food | empty_stomach | at_night | with_food
  note: string;
  times: string[];   // "HH:MM", 24-hour
  start: string;     // YYYY-MM-DD
  end: string;       // YYYY-MM-DD or '' (no end)
  weekly: boolean;   // once a week, on the weekday of `start`
  paused: boolean;
  createdAt: string;
}

const KEYS = { records: 'swasthya.records.v1', reminders: 'swasthya.reminders.v1', taken: 'swasthya.taken.v1' } as const;
/** "Taken" ticks are kept for this many days, then dropped. */
const TAKEN_KEEP_DAYS = 14;

const pad = (n: number) => String(n).padStart(2, '0');

/** Saved reminders in the current shape (older ones are migrated once and saved back quietly). */
function readReminders(): Reminder[] {
  const raw = read<StoredReminder>(KEYS.reminders);
  const items = raw.map(migrateReminder);
  if (items.some((r, i) => r !== (raw[i] as unknown))) {
    try { localStorage.setItem(KEYS.reminders, JSON.stringify(items)); } catch { /* shown migrated anyway */ }
  }
  return items;
}
/** YYYY-MM-DD in the user's own time zone. */
export const localDate = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

/** Does this reminder apply on that day? (not paused, within its dates; weekly ones only on the start weekday) */
export function activeOn(r: Reminder, day: Date): boolean {
  if (r.paused) return false;
  const d = localDate(day);
  if (d < r.start || (r.end && d > r.end)) return false;
  return !r.weekly || new Date(`${r.start}T00:00:00`).getDay() === day.getDay();
}

/** Today's doses — one entry per reminder time, in time order. */
export function dosesOn(reminders: Reminder[], day: Date): { reminder: Reminder; time: string }[] {
  return reminders.filter((r) => activeOn(r, day))
    .flatMap((r) => r.times.map((time) => ({ reminder: r, time })))
    .sort((a, b) => a.time.localeCompare(b.time) || a.reminder.medicine.localeCompare(b.reminder.medicine));
}
type Listener = () => void;
const listeners = new Set<Listener>();

function read<T>(key: string): T[] {
  try {
    const raw = localStorage.getItem(key);
    const v = raw ? JSON.parse(raw) : [];
    return Array.isArray(v) ? (v as T[]) : [];
  } catch {
    return []; // storage blocked / corrupt: behave as empty
  }
}

function write<T>(key: string, items: T[]): void {
  try {
    localStorage.setItem(key, JSON.stringify(items));
  } catch {
    throw new Error('storage-unavailable'); // full or blocked — the page shows a message
  }
  listeners.forEach((l) => l());
}

export const newId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;

export const storage = {
  records: {
    list: async (): Promise<SavedRecord[]> =>
      read<SavedRecord>(KEYS.records).sort((a, b) => b.createdAt.localeCompare(a.createdAt)),
    add: async (type: RecordType, data: RecordData): Promise<SavedRecord> => {
      const rec: SavedRecord = { id: newId(), type, createdAt: new Date().toISOString(), data };
      write(KEYS.records, [...read<SavedRecord>(KEYS.records), rec]);
      return rec;
    },
    remove: async (id: string): Promise<void> => write(KEYS.records, read<SavedRecord>(KEYS.records).filter((r) => r.id !== id)),
  },
  reminders: {
    list: async (): Promise<Reminder[]> => readReminders().sort((a, b) => a.medicine.localeCompare(b.medicine)),
    /** add or update (same id) */
    save: async (rem: Reminder): Promise<void> => {
      const all = readReminders().filter((r) => r.id !== rem.id);
      write(KEYS.reminders, [...all, rem]);
    },
    saveMany: async (items: Reminder[]): Promise<void> => write(KEYS.reminders, [...readReminders(), ...items]),
    remove: async (id: string): Promise<void> => write(KEYS.reminders, readReminders().filter((r) => r.id !== id)),
  },
  /** "Taken" ticks on Today's medicines, saved per day as "YYYY-MM-DD|reminderId|HH:MM". */
  taken: {
    list: async (day: string): Promise<Set<string>> =>
      new Set(read<string>(KEYS.taken).filter((k) => k.startsWith(`${day}|`)).map((k) => k.slice(day.length + 1))),
    set: async (day: string, reminderId: string, time: string, taken: boolean): Promise<void> => {
      const key = `${day}|${reminderId}|${time}`;
      const oldest = new Date();
      oldest.setDate(oldest.getDate() - TAKEN_KEEP_DAYS);
      const keep = read<string>(KEYS.taken).filter((k) => k !== key && k.slice(0, 10) >= localDate(oldest));
      write(KEYS.taken, taken ? [...keep, key] : keep);
    },
  },
  /** "Delete all my data": every saved record, reminder and "taken" tick on this device. */
  clearAll: async (): Promise<void> => {
    try {
      localStorage.removeItem(KEYS.records);
      localStorage.removeItem(KEYS.reminders);
      localStorage.removeItem(KEYS.taken);
    } catch { /* nothing stored */ }
    listeners.forEach((l) => l());
  },
  /** Called after any change (also from other tabs). Returns an unsubscribe function. */
  subscribe: (fn: Listener): (() => void) => {
    listeners.add(fn);
    const onStorage = (e: StorageEvent) => { if (!e.key || e.key.startsWith('swasthya.')) fn(); };
    window.addEventListener('storage', onStorage);
    return () => { listeners.delete(fn); window.removeEventListener('storage', onStorage); };
  },
};

/** The parts of an analysed document worth saving (no image, no raw OCR text). */
export function documentRecord(d: {
  is_prescription: boolean; document_type_label: string; medicines: SavedMedicine[]; test_results: SavedTest[];
  doctor_info?: { doctorName?: string | null; clinicName?: string | null; date?: string | null };
  patient_info?: { age?: string; gender?: string; gender_en?: string };
}, labelEn?: string): { type: RecordType; data: RecordData } {
  const base = { doctorName: d.doctor_info?.doctorName ?? null, clinicName: d.doctor_info?.clinicName ?? null,
    documentDate: d.doctor_info?.date ?? null };
  if (d.is_prescription) {
    return { type: 'prescription', data: { ...base, medicines: d.medicines.map((m) => ({
      brandName: m.brandName, genericName: m.genericName, dosage: m.dosage,
      frequency: m.frequency_en ?? m.frequency, timing: m.timing_en ?? m.timing, duration: m.duration_en ?? m.duration,
      specialInstructions: m.specialInstructions_en ?? m.specialInstructions, commonUse: m.commonUse_en ?? m.commonUse,
    })) } };
  }
  return { type: 'report', data: { ...base, label_en: labelEn,
    patientSex: d.patient_info?.gender_en ?? null, patientAge: d.patient_info?.age ?? null, tests: d.test_results.map((x) => ({
    name: x.name, value: x.value, numericValue: x.numericValue, unit: x.unit,
    referenceRange: x.referenceRange_en ?? x.referenceRange, status: x.status, direction: x.direction,
    explanation_en: x.explanation_en ?? x.explanation,
  })) } };
}
