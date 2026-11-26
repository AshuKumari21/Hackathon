import { useEffect, useState } from 'react';
import { BellOff, BellRing, Info, Pause, Pencil, Play, Plus, Trash2, X } from 'lucide-react';
import { api, errorText } from '../lib/api';
import { ui, type Strings } from '../lib/i18n';
import { reminderDetail, timingCode, timingLabel } from '../lib/reminderText';
import { newId, storage, type Reminder, type SavedMedicine } from '../lib/storage';
import { ErrorNote, SectionTitle } from './ui';

const today = () => new Date().toISOString().slice(0, 10);

/** End date from a prescription duration such as "5 days" / "2 weeks" / "1 months" ('' if unknown). */
function endFrom(start: string, duration: string | undefined): string {
  const m = /(\d+)\s*(day|week|month)/i.exec(duration ?? '');
  if (!m) return '';
  const n = Number(m[1]) * (m[2].toLowerCase().startsWith('week') ? 7 : m[2].toLowerCase().startsWith('month') ? 30 : 1);
  const d = new Date(`${start}T00:00:00`);
  d.setDate(d.getDate() + Math.max(0, n - 1));
  return d.toISOString().slice(0, 10);
}

/** Kept with a reminder: only what the prescription says — the strength as printed and when to take it (as a code,
 *  so it follows the app language). A timing the app does not recognise is kept as printed, in the note. */
function detailsFrom(m: SavedMedicine): Pick<Reminder, 'dosage' | 'timing' | 'note'> {
  const printed = m.timing_en || m.timing || '';
  const timing = timingCode(m.timing_en) ?? timingCode(m.timing);
  return { dosage: (m.dosage ?? '').trim(), timing, note: timing ? '' : printed.trim() };
}

interface Draft extends Reminder { asNeeded: boolean; unknown: boolean }

function TimesEditor({ times, onChange, t }: { times: string[]; onChange: (v: string[]) => void; t: Strings }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      {times.map((tm, i) => (
        <span key={i} className="flex items-center gap-1 rounded-lg border border-line bg-white ps-2">
          <input type="time" value={tm} aria-label={t.remTimes} onChange={(e) => onChange(times.map((x, j) => (j === i ? e.target.value : x)))}
            className="min-h-[40px] bg-transparent text-[15px] text-ink focus:outline-none" />
          <button type="button" onClick={() => onChange(times.filter((_, j) => j !== i))} className="p-2 text-muted hover:text-crit" aria-label={t.remRemove}><X size={14} /></button>
        </span>
      ))}
      <button type="button" onClick={() => onChange([...times, '08:00'])} className="btn-ghost min-h-[40px] px-2 text-sm text-brand"><Plus size={16} /> {t.remAddTime}</button>
    </div>
  );
}

function ReminderForm({ initial, onSave, onCancel, t, language }: {
  initial: Reminder; onSave: (r: Reminder) => void; onCancel: () => void; t: Strings; language: string;
}) {
  const [r, setR] = useState<Reminder>(initial);
  const [hint, setHint] = useState<string | null>(null);
  const valid = r.medicine.trim() && r.times.length > 0;
  return (
    <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); if (valid) onSave({ ...r, medicine: r.medicine.trim(), note: r.note.trim() }); else setHint(t.remNeedTime); }}>
      <label className="block space-y-1">
        <span className="text-sm font-medium text-ink">{t.remMedicine}</span>
        <input dir="auto" required value={r.medicine} onChange={(e) => setR({ ...r, medicine: e.target.value })} className="input min-h-[44px]" />
      </label>
      <div className="space-y-1">
        <label htmlFor={`rem-note-${r.id}`} className="block text-sm font-medium text-ink">{t.remHowTo}</label>
        {(r.dosage || r.timing) && (
          <div className="flex flex-wrap gap-2">
            {r.dosage && (
              <span className="chip-muted"><span dir="ltr">{r.dosage}</span>
                <button type="button" onClick={() => setR({ ...r, dosage: '' })} aria-label={`${t.remRemove}: ${r.dosage}`} className="hover:text-crit"><X size={14} /></button>
              </span>
            )}
            {r.timing && (
              <span className="chip-muted">{timingLabel(r.timing, language)}
                <button type="button" onClick={() => setR({ ...r, timing: null })} aria-label={`${t.remRemove}: ${timingLabel(r.timing, language)}`} className="hover:text-crit"><X size={14} /></button>
              </span>
            )}
          </div>
        )}
        <input id={`rem-note-${r.id}`} dir="auto" value={r.note} onChange={(e) => setR({ ...r, note: e.target.value })} className="input min-h-[44px]" />
      </div>
      <div className="space-y-1">
        <span className="text-sm font-medium text-ink">{t.remTimes}</span>
        <TimesEditor times={r.times} onChange={(times) => setR({ ...r, times })} t={t} />
      </div>
      <div className="grid gap-3 min-[400px]:grid-cols-2">
        <label className="block space-y-1">
          <span className="text-sm font-medium text-ink">{t.remStart}</span>
          <input type="date" required value={r.start} onChange={(e) => setR({ ...r, start: e.target.value })} className="input min-h-[44px]" />
        </label>
        <label className="block space-y-1">
          <span className="text-sm font-medium text-ink">{t.remEnd}</span>
          <input type="date" value={r.end} min={r.start} onChange={(e) => setR({ ...r, end: e.target.value })} className="input min-h-[44px]" />
        </label>
      </div>
      {hint && <p role="alert" className="text-sm text-crit">{hint}</p>}
      <div className="flex flex-wrap gap-2">
        <button type="submit" className="btn-primary min-h-[44px]">{t.remSave}</button>
        <button type="button" onClick={onCancel} className="btn-ghost min-h-[44px] border border-line">{t.remCancel}</button>
      </div>
    </form>
  );
}

function NotificationSetting({ t }: { t: Strings }) {
  const supported = typeof window !== 'undefined' && 'Notification' in window;
  const [perm, setPerm] = useState<string>(supported ? Notification.permission : 'unsupported');
  if (!supported) return <p className="text-sm text-muted">{t.remNotifyUnsupported}</p>;
  if (perm === 'granted') return <p className="flex items-center gap-2 text-sm text-ok"><BellRing size={16} /> {t.remNotifyEnabled}</p>;
  if (perm === 'denied') return <p className="flex items-center gap-2 text-sm text-muted"><BellOff size={16} /> {t.remNotifyBlocked}</p>;
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-xl border border-line bg-page p-3">
      <div className="min-w-[12rem] flex-1">
        <p className="font-medium text-ink">{t.remNotifyTitle}</p>
        <p className="text-sm text-muted">{t.remNotifyBody}</p>
      </div>
      <button onClick={() => { void Notification.requestPermission().then(setPerm); }} className="btn-secondary min-h-[44px]"><BellRing size={18} /> {t.remNotifyOn}</button>
    </div>
  );
}

/**
 * Medicine reminders the user sets: from a prescription (suggested times, editable) or added by hand.
 * The app never invents a dose — a reminder keeps only what the prescription says (strength as printed, when to take
 * it) and what the user typed.
 */
export function RemindersTimeline({ language, fromPrescription, onConsumed }: {
  language: string; fromPrescription?: SavedMedicine[] | null; onConsumed?: () => void;
}) {
  const t = ui(language);
  const [items, setItems] = useState<Reminder[]>([]);
  const [drafts, setDrafts] = useState<Draft[] | null>(null);
  const [editing, setEditing] = useState<Reminder | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = () => { void storage.reminders.list().then(setItems); };
    load();
    return storage.subscribe(load);
  }, []);

  // a prescription handed over from Prescriptions & reports / Health records -> suggested reminders to check
  useEffect(() => {
    if (!fromPrescription?.length) return;
    const meds = fromPrescription;
    onConsumed?.();
    api.reminderSuggest(meds.map((m) => ({ name: m.brandName || m.genericName, frequency: m.frequency_en ?? m.frequency ?? '' })))
      .then((r) => {
        const start = today();
        setDrafts(r.suggestions.map((s, i) => ({
          id: newId(), medicine: [meds[i].brandName, meds[i].genericName && meds[i].genericName !== meds[i].brandName ? `(${meds[i].genericName})` : '']
            .filter(Boolean).join(' '),
          ...detailsFrom(meds[i]), times: s.times, start, end: endFrom(start, meds[i].duration_en ?? meds[i].duration),
          weekly: s.weekly, paused: false, createdAt: new Date().toISOString(), asNeeded: s.as_needed, unknown: !s.known,
        })));
      })
      .catch((e) => setError(errorText(e, t)));
  }, [fromPrescription]); // eslint-disable-line react-hooks/exhaustive-deps

  const save = async (r: Reminder) => {
    try { await storage.reminders.save(r); setEditing(null); } catch { setError(t.errGeneric); }
  };
  const saveDrafts = async () => {
    if (!drafts) return;
    const ready = drafts.filter((d) => d.times.length > 0).map(({ asNeeded: _a, unknown: _u, ...r }) => r);
    try { await storage.reminders.saveMany(ready); setDrafts(null); } catch { setError(t.errGeneric); }
  };
  const remove = async (r: Reminder) => { if (window.confirm(t.remDeleteConfirm)) await storage.reminders.remove(r.id); };
  const blank = (): Reminder => ({ id: newId(), medicine: '', dosage: '', timing: null, note: '', times: ['08:00'], start: today(), end: '', weekly: false, paused: false,
    createdAt: new Date().toISOString() });

  return (
    <div className="space-y-6">
      <SectionTitle icon={<BellRing />} title={t.reminders} desc={t.remDesc}
        right={!editing && <button onClick={() => setEditing(blank())} className="btn-primary min-h-[44px]"><Plus size={18} /> {t.remAdd}</button>} />

      <div className="mx-auto max-w-3xl space-y-4">
        <p className="flex items-start gap-2 rounded-xl border border-attn/25 bg-attn-tint p-3 text-[15px] text-ink">
          <Info size={18} className="mt-0.5 flex-shrink-0 text-attn" /> {t.remNoDose}
        </p>
        <NotificationSetting t={t} />
        {error && <ErrorNote message={error} />}

        {drafts && (
          <section className="card space-y-4 p-4 sm:p-5">
            <div>
              <h2 className="text-lg font-semibold text-ink">{t.remFromRx}</h2>
              <p className="text-sm text-muted">{t.remFromRxHint}</p>
            </div>
            <ul className="space-y-3">
              {drafts.map((d) => (
                <li key={d.id} className="space-y-2 rounded-xl border border-line p-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="font-semibold text-ink">{d.medicine}</p>
                      {reminderDetail(d, language) && <p dir="auto" className="text-sm text-muted">{reminderDetail(d, language)}</p>}
                    </div>
                    <button onClick={() => setDrafts(drafts.filter((x) => x.id !== d.id))} className="btn-ghost min-h-[40px] px-2 text-sm"><X size={16} /> {t.remRemove}</button>
                  </div>
                  {d.asNeeded && <p className="text-sm text-attn">{t.remAsNeeded}</p>}
                  {d.unknown && <p className="text-sm text-attn">{t.remUnknownFreq}</p>}
                  {d.weekly && <p className="text-sm text-muted">{t.remWeekly}</p>}
                  <TimesEditor times={d.times} onChange={(times) => setDrafts(drafts.map((x) => (x.id === d.id ? { ...x, times } : x)))} t={t} />
                </li>
              ))}
            </ul>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => void saveDrafts()} className="btn-primary min-h-[44px]">{t.remSaveAll}</button>
              <button onClick={() => setDrafts(null)} className="btn-ghost min-h-[44px] border border-line">{t.remCancel}</button>
            </div>
          </section>
        )}

        {editing && (
          <section className="card p-4 sm:p-5">
            <ReminderForm key={editing.id} initial={editing} onSave={(r) => void save(r)} onCancel={() => setEditing(null)} t={t} language={language} />
          </section>
        )}

        {items.length === 0 && !drafts && !editing && (
          <p className="rounded-xl border border-dashed border-line bg-white p-6 text-center text-base text-muted">{t.remEmpty}</p>
        )}
        <ul className="space-y-3">
          {items.map((r) => (
            <li key={r.id} className={`card space-y-2 p-4 ${r.paused ? 'opacity-70' : ''}`}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="min-w-0">
                  <p dir="auto" className="text-lg font-semibold text-ink">{r.medicine}</p>
                  {reminderDetail(r, language) && <p dir="auto" className="text-sm text-muted">{reminderDetail(r, language)}</p>}
                </div>
                {r.paused && <span className="chip-muted">{t.remPaused}</span>}
              </div>
              <div className="flex flex-wrap gap-1.5">{r.times.map((tm) => <span key={tm} className="chip-brand">{tm}</span>)}</div>
              <p className="text-sm text-muted">{r.start}{r.end ? ` → ${r.end}` : ''}{r.weekly ? ` · ${t.remWeekly}` : ''}</p>
              <div className="flex flex-wrap gap-2 pt-1">
                <button onClick={() => void save({ ...r, paused: !r.paused })} className="btn-ghost min-h-[40px] border border-line px-3 text-sm">
                  {r.paused ? <><Play size={16} /> {t.remResume}</> : <><Pause size={16} /> {t.remPause}</>}
                </button>
                <button onClick={() => setEditing(r)} className="btn-ghost min-h-[40px] border border-line px-3 text-sm"><Pencil size={16} /> {t.remEdit}</button>
                <button onClick={() => void remove(r)} className="btn-ghost min-h-[40px] border border-line px-3 text-sm text-crit"><Trash2 size={16} /> {t.remDelete}</button>
              </div>
            </li>
          ))}
        </ul>
        <p className="text-sm text-muted">{t.recPrivacy}</p>
      </div>
    </div>
  );
}
