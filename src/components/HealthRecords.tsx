import { useEffect, useMemo, useState } from 'react';
import {
  ArrowLeft, BellRing, FileText, FlaskConical, FolderHeart, HelpCircle, Loader2, Stethoscope, Trash2, TrendingDown, TrendingUp, Upload,
} from 'lucide-react';
import { api, errorText, type PredictResult, type RenderedRecord, type UrgencyResult } from '../lib/api';
import { fmt, speechLocale, ui, type Strings } from '../lib/i18n';
import { storage, type SavedMedicine, type SavedRecord } from '../lib/storage';
import type { NavTab } from '../types';
import { ResultBody, UrgencyBanner } from './HealthCheckup';
import { ReadAloudButton } from './ReadAloud';
import { ErrorNote, SectionTitle, StatusChip } from './ui';

const ICON = { prescription: FileText, report: FlaskConical, checkup: Stethoscope } as const;

function typeLabel(r: SavedRecord, t: Strings): string {
  return r.type === 'prescription' ? t.recTypePrescription : r.type === 'report' ? t.recTypeReport : t.recTypeCheckup;
}

/** Dates in the app language, written with 0-9 digits. */
function dateText(iso: string, language: string): string {
  try {
    return new Date(iso).toLocaleDateString(`${speechLocale(language)}-u-nu-latn`, { day: 'numeric', month: 'short', year: 'numeric' });
  } catch {
    return iso.slice(0, 10);
  }
}

interface TrendPoint { date: string; value: number; unit: string; status: string }

/** Lab tests found (with a number) in two or more saved reports, oldest first. */
function trendsOf(records: SavedRecord[]): Map<string, TrendPoint[]> {
  const m = new Map<string, TrendPoint[]>();
  for (const r of records) {
    if (r.type !== 'report') continue;
    for (const x of r.data.tests ?? []) {
      if (x.numericValue == null) continue;
      const list = m.get(x.name) ?? [];
      list.push({ date: r.data.documentDate || r.createdAt, value: x.numericValue, unit: x.unit, status: x.status });
      m.set(x.name, list);
    }
  }
  for (const [k, v] of m) {
    if (v.length < 2) m.delete(k);
    else v.sort((a, b) => a.date.localeCompare(b.date));
  }
  return m;
}

export function HealthRecords({ language, onNavigate, onCreateReminders, openRecordId, onOpenedRecord }: {
  language: string; onNavigate: (tab: NavTab) => void; onCreateReminders: (meds: SavedMedicine[]) => void;
  /** open this record straight away (from Home) */
  openRecordId?: string | null; onOpenedRecord?: () => void;
}) {
  const t = ui(language);
  const [records, setRecords] = useState<SavedRecord[]>([]);
  const [openId, setOpenId] = useState<string | null>(openRecordId ?? null);
  const [rendered, setRendered] = useState<RenderedRecord | null>(null);
  const [checkup, setCheckup] = useState<{ predict: PredictResult; urgency: UrgencyResult } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [labels, setLabels] = useState<Map<string, string>>(new Map());
  const [trendNames, setTrendNames] = useState<Map<string, string>>(new Map());

  // the record asked for from Home is open now; forget the request so the sidebar link shows the list next time
  useEffect(() => { if (openRecordId) onOpenedRecord?.(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const load = () => { void storage.records.list().then(setRecords); };
    load();
    return storage.subscribe(load);
  }, []);

  // symptom labels in the current language (for check-up records)
  useEffect(() => {
    let alive = true;
    api.checkupSymptoms(language).then((r) => {
      if (alive) setLabels(new Map(r.areas.flatMap((a) => a.symptoms.map((s) => [s.key, s.label] as [string, string]))));
    }).catch(() => { /* English keys are shown */ });
    return () => { alive = false; };
  }, [language]);

  const trends = useMemo(() => trendsOf(records), [records]);
  // translated names of the tests that have a trend
  useEffect(() => {
    if (!trends.size) return;
    let alive = true;
    const tests = [...trends.keys()].map((name) => ({ name, value: '', numericValue: null, unit: '', referenceRange: '', status: 'NORMAL' }));
    api.renderRecord('report', { tests }, language)
      .then((r) => { if (alive) setTrendNames(new Map((r.test_results ?? []).map((x) => [x.name, x.displayName ?? x.name]))); })
      .catch(() => { /* English names are shown */ });
    return () => { alive = false; };
  }, [trends, language]);

  const open = records.find((r) => r.id === openId) ?? null;
  // the opened record, shown in the current language (asked again when the language changes)
  useEffect(() => {
    if (!open) return;
    let alive = true;
    if (open.type === 'checkup') {
      const d = open.data;
      const describe = [...(d.symptoms ?? []), d.text ?? ''].filter(Boolean).join(', ');
      api.predict(describe || 'unwell', language)
        .then(async (p) => {
          const u = await api.urgency({ symptoms: d.symptoms ?? [], text: d.text ?? '', days: d.days ?? null, severity: d.severity ?? null,
            age_group: d.age_group ?? null, red_flags: d.red_flags ?? {}, condition: d.condition ?? null, language });
          if (alive) { setCheckup({ predict: p, urgency: u }); setError(null); }
        })
        .catch((e) => { if (alive) setError(errorText(e, t)); });
    } else {
      api.renderRecord(open.type, open.data, language)
        .then((r) => { if (alive) { setRendered(r); setError(null); } })
        .catch((e) => { if (alive) setError(errorText(e, t)); });
    }
    return () => { alive = false; };
  }, [open, language]); // eslint-disable-line react-hooks/exhaustive-deps

  const show = (id: string | null) => { setRendered(null); setCheckup(null); setError(null); setOpenId(id); };
  const remove = async (r: SavedRecord) => {
    if (!window.confirm(t.recDeleteConfirm)) return;
    await storage.records.remove(r.id);
    if (openId === r.id) show(null);
  };
  const removeAll = async () => {
    if (!window.confirm(t.recDeleteAllConfirm)) return;
    await storage.clearAll();
    show(null);
  };

  const summary = (r: SavedRecord): string => {
    if (r.type === 'report') {
      const tests = r.data.tests ?? [];
      const out = tests.filter((x) => x.status !== 'NORMAL').length;
      return [fmt(t.recTests, { n: tests.length }), out ? fmt(t.recOutside, { n: out }) : ''].filter(Boolean).join(' · ');
    }
    if (r.type === 'prescription') return (r.data.medicines ?? []).map((m) => m.brandName || m.genericName).join(', ');
    return [...(r.data.symptoms ?? []).map((k) => labels.get(k) ?? k), r.data.text ?? ''].filter(Boolean).join(', ');
  };

  // ---- one record ----------------------------------------------------------------------------------------------
  if (open) {
    const Icon = ICON[open.type];
    const spoken = rendered
      ? [rendered.document_type_label, rendered.overall_summary.plainLanguageOverview,
         ...(rendered.test_results ?? []).map((x) => `${x.displayName ?? x.name}: ${x.value} ${x.unit}. ${x.explanation ?? ''}`),
         ...(rendered.medicines ?? []).map((m) => [m.brandName, m.dosage, m.frequency, m.timing, m.duration].filter(Boolean).join(', '))].join('. ')
      : '';
    return (
      <div className="space-y-6">
        <button onClick={() => show(null)} className="btn-ghost min-h-[44px] px-3"><ArrowLeft size={18} className="rtl:rotate-180" /> {t.recClose}</button>
        <section className="card mx-auto max-w-3xl space-y-5 p-4 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <span className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand"><Icon /></span>
              <div className="min-w-0">
                <h2 className="text-xl font-bold text-ink">{rendered?.document_type_label ?? typeLabel(open, t)}</h2>
                <p className="text-sm text-muted">{fmt(t.recSavedOn, { date: dateText(open.createdAt, language) })}
                  {open.data.documentDate ? ` · ${open.data.documentDate}` : ''}</p>
              </div>
            </div>
            {spoken && <ReadAloudButton key={`${language}:${open.id}`} text={spoken} lang={language} uiLang={language} className="btn-secondary btn-sm" />}
          </div>
          {error && <ErrorNote message={error} />}
          {!error && !rendered && !checkup && <p className="flex items-center gap-2 text-muted"><Loader2 className="animate-spin" size={18} /> {t.haPreparing}</p>}

          {checkup && (
            <>
              <UrgencyBanner u={checkup.urgency} t={t} language={language} />
              <ResultBody r={checkup.predict} t={t} language={language} urgency={checkup.urgency} />
            </>
          )}

          {rendered && (
            <div className="space-y-5">
              {rendered.overall_summary.plainLanguageOverview && <p dir="auto" className="text-base text-ink regional-text">{rendered.overall_summary.plainLanguageOverview}</p>}
              {rendered.overall_summary.safetyAlert && <p role="alert" className="rounded-xl border border-crit/30 bg-crit-tint p-3 font-semibold text-crit">{rendered.overall_summary.safetyAlert}</p>}
              {(rendered.test_results ?? []).length > 0 && (
                <ul className="divide-y divide-line rounded-xl border border-line">
                  {rendered.test_results!.map((x) => (
                    <li key={x.id ?? x.name} className="space-y-1 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-ink">{x.displayName ?? x.name}</span>
                        <span className="flex items-center gap-2"><span dir="ltr" className="font-mono text-ink">{x.value} {x.unit}</span><StatusChip status={x.status} lang={language} /></span>
                      </div>
                      {x.referenceRange && <p dir="ltr" className="text-start text-xs text-muted">{t.daNormalRange} {x.referenceRange}</p>}
                      {x.explanation && <p dir="auto" className="text-sm text-muted regional-text">{x.explanation}</p>}
                    </li>
                  ))}
                </ul>
              )}
              {(rendered.medicines ?? []).length > 0 && (
                <>
                  <ul className="space-y-3">
                    {rendered.medicines!.map((m, i) => (
                      <li key={`${m.genericName}-${i}`} className="space-y-1 rounded-xl border border-line p-3">
                        <p className="font-semibold text-ink">{m.brandName}{m.genericName && m.genericName !== m.brandName ? ` (${m.genericName})` : ''} {m.dosage}</p>
                        <p className="text-[15px] text-ink">{[m.frequency, m.timing, m.duration].filter(Boolean).join(' · ')}</p>
                        {m.commonUse && <p dir="auto" className="text-sm text-muted">{t.daCommonlyUsed}: {m.commonUse}</p>}
                        {m.specialInstructions && <p dir="auto" className="text-sm text-muted">{t.daKeepInMind}: {m.specialInstructions}</p>}
                      </li>
                    ))}
                  </ul>
                  <button onClick={() => onCreateReminders(rendered.medicines as SavedMedicine[])} className="btn-secondary min-h-[48px]">
                    <BellRing size={18} /> {t.recCreateReminders}
                  </button>
                </>
              )}
              {rendered.doctor_questions.length > 0 && (
                <div>
                  <h3 className="mb-2 font-semibold text-ink">{t.daAskDoctor}</h3>
                  <ul className="space-y-1.5">{rendered.doctor_questions.map((q) => <li key={q} className="flex gap-2 text-[15px] text-ink"><HelpCircle size={18} className="mt-0.5 flex-shrink-0 text-brand" />{q}</li>)}</ul>
                </div>
              )}
            </div>
          )}
          <button onClick={() => void remove(open)} className="btn-ghost min-h-[44px] border border-line text-crit"><Trash2 size={18} /> {t.recDelete}</button>
        </section>
      </div>
    );
  }

  // ---- list ------------------------------------------------------------------------------------------------------
  return (
    <div className="space-y-6">
      <SectionTitle icon={<FolderHeart />} title={t.memory} desc={t.recDesc} />
      <div className="mx-auto max-w-3xl space-y-5">
        {records.length === 0 ? (
          <section className="card space-y-4 p-6 text-center">
            <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-brand-tint text-brand"><FolderHeart /></span>
            <h2 className="text-xl font-semibold text-ink">{t.recEmptyTitle}</h2>
            <p className="text-base text-muted">{t.recEmptyBody}</p>
            <div className="flex flex-col justify-center gap-3 sm:flex-row">
              <button onClick={() => onNavigate('scanner')} className="btn-primary min-h-[48px]"><Upload size={18} /> {t.recUpload}</button>
              <button onClick={() => onNavigate('predictor')} className="btn-secondary min-h-[48px]"><Stethoscope size={18} /> {t.recStartCheckup}</button>
            </div>
          </section>
        ) : (
          <>
            {trends.size > 0 && (
              <section className="card space-y-3 p-4 sm:p-5">
                <div>
                  <h2 className="text-lg font-semibold text-ink">{t.recTrends}</h2>
                  <p className="text-sm text-muted">{t.recTrendHint}</p>
                </div>
                <ul className="space-y-2">
                  {[...trends].map(([name, pts]) => {
                    const first = pts[0].value, last = pts[pts.length - 1].value;
                    const Arrow = last > first ? TrendingUp : last < first ? TrendingDown : null;
                    return (
                      <li key={name} className="rounded-lg bg-page p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-semibold text-ink">{trendNames.get(name) ?? name}</span>
                          <StatusChip status={pts[pts.length - 1].status as 'NORMAL' | 'NEEDS_ATTENTION' | 'CRITICAL'} lang={language} />
                        </div>
                        <p dir="ltr" className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[15px] text-ink">
                          {pts.map((p, i) => (
                            <span key={i} className="flex items-center gap-2">
                              {i > 0 && <span className="text-muted">→</span>}
                              <span><span className="font-mono">{p.value}</span> <span className="text-xs text-muted">({dateText(p.date, language)})</span></span>
                            </span>
                          ))}
                          <span className="text-sm text-muted">{pts[0].unit}</span>
                          {Arrow && <Arrow size={18} className="text-brand" aria-hidden />}
                        </p>
                      </li>
                    );
                  })}
                </ul>
              </section>
            )}
            <ul className="space-y-3">
              {records.map((r) => {
                const Icon = ICON[r.type];
                return (
                  <li key={r.id} className="card flex flex-wrap items-center gap-3 p-4">
                    <span className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand"><Icon /></span>
                    <button onClick={() => show(r.id)} className="min-w-0 flex-1 text-start">
                      <span className="block font-semibold text-ink">{typeLabel(r, t)}</span>
                      <span className="block text-sm text-muted">{dateText(r.createdAt, language)}</span>
                      <span dir="auto" className="block truncate text-[15px] text-ink">{summary(r)}</span>
                    </button>
                    <div className="flex gap-2">
                      <button onClick={() => show(r.id)} className="btn-secondary btn-sm min-h-[40px]">{t.recOpen}</button>
                      <button onClick={() => void remove(r)} className="btn-ghost min-h-[40px] px-2 text-crit" aria-label={t.recDelete}><Trash2 size={18} /></button>
                    </div>
                  </li>
                );
              })}
            </ul>
            <button onClick={() => void removeAll()} className="btn-ghost min-h-[44px] border border-crit/30 text-crit"><Trash2 size={18} /> {t.recDeleteAll}</button>
          </>
        )}
        <p className="text-sm text-muted">{t.recPrivacy}</p>
      </div>
    </div>
  );
}
