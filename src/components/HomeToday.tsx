import { useEffect, useState, type ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, ChevronRight, CircleAlert, FileText, FlaskConical, Pill, Stethoscope, Upload } from 'lucide-react';
import { api, type RenderedRecord } from '../lib/api';
import { fmt, speechLocale, ui } from '../lib/i18n';
import { reminderDetail } from '../lib/reminderText';
import { dosesOn, localDate, storage, type Reminder, type SavedRecord } from '../lib/storage';
import type { NavTab } from '../types';

const savedDate = (iso: string, lang: string) => {
  try {
    return new Date(iso).toLocaleDateString(`${speechLocale(lang)}-u-nu-latn`, { day: 'numeric', month: 'short', year: 'numeric' });
  } catch {
    return iso.slice(0, 10);
  }
};

/** Home: today's doses from the user's own reminders, each with a "Taken" tick saved for the day. */
export function TodayMedicines({ language, onNavigate }: { language: string; onNavigate: (tab: NavTab) => void }) {
  const t = ui(language);
  const [reminders, setReminders] = useState<Reminder[] | null>(null);
  const [taken, setTaken] = useState<Set<string>>(new Set());
  const [now, setNow] = useState(() => new Date());
  const day = localDate(now);

  useEffect(() => {
    const load = () => { void storage.reminders.list().then(setReminders); };
    load();
    return storage.subscribe(load);
  }, []);
  useEffect(() => {
    let alive = true;
    const load = () => { void storage.taken.list(day).then((s) => { if (alive) setTaken(s); }); };
    load();
    const off = storage.subscribe(load);
    return () => { alive = false; off(); };
  }, [day]);
  // a new day starts a fresh list; the minute also tells which doses are already due
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 60000);
    return () => clearInterval(id);
  }, []);

  const doses = reminders ? dosesOn(reminders, now) : [];
  const done = doses.filter((d) => taken.has(`${d.reminder.id}|${d.time}`)).length;
  const nowHm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;

  return (
    <section className="card space-y-4 p-5" aria-labelledby="home-meds">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="home-meds" className="flex items-center gap-2 text-lg font-semibold text-ink"><Pill size={20} className="text-brand" /> {t.homeMedsTitle}</h2>
        {doses.length > 0 && <span className={done === doses.length ? 'chip-ok' : 'chip-muted'}>{fmt(t.homeMedsProgress, { done, total: doses.length })}</span>}
      </div>

      {reminders && reminders.length === 0 && (
        <div className="space-y-3 rounded-lg bg-page p-4">
          <p className="text-base text-ink">{t.homeMedsEmpty}</p>
          <button onClick={() => onNavigate('scanner')} className="btn-primary btn-sm"><Upload size={16} /> {t.homeMedsUpload}</button>
        </div>
      )}
      {reminders && reminders.length > 0 && doses.length === 0 && <p className="text-base text-muted">{t.homeMedsNoneToday}</p>}

      {doses.length > 0 && (
        <ul className="divide-y divide-line">
          {doses.map(({ reminder: r, time }) => {
            const key = `${r.id}|${time}`;
            const isTaken = taken.has(key);
            const due = !isTaken && time <= nowHm;
            return (
              <li key={key}>
                <label className="flex cursor-pointer items-start gap-3 py-3">
                  <span dir="ltr" className={`mt-0.5 w-14 flex-shrink-0 font-mono text-base font-semibold ${due ? 'text-attn' : 'text-ink'}`}>{time}</span>
                  <span className="min-w-0 flex-1">
                    <span dir="auto" className={`block break-words font-semibold ${isTaken ? 'text-muted line-through' : 'text-ink'}`}>{r.medicine}</span>
                    {reminderDetail(r, language) && <span dir="auto" className="block text-sm text-muted">{reminderDetail(r, language)}</span>}
                  </span>
                  <span className="flex flex-shrink-0 items-center gap-2 text-sm text-muted">
                    <input type="checkbox" checked={isTaken} className="h-5 w-5 accent-brand"
                      aria-label={`${t.homeMedsTaken}: ${r.medicine} ${time}`}
                      onChange={(e) => { void storage.taken.set(day, r.id, time, e.target.checked); }} />
                    <span aria-hidden="true">{t.homeMedsTaken}</span>
                  </span>
                </label>
              </li>
            );
          })}
        </ul>
      )}

      {reminders && reminders.length > 0 && (
        <button onClick={() => onNavigate('reminders')} className="flex items-center gap-1 text-[15px] font-semibold text-brand hover:underline">
          {t.homeMedsManage} <ChevronRight size={18} className="rtl:rotate-180" />
        </button>
      )}
    </section>
  );
}

type ReportTest = { name: string; displayName?: string; value: string; unit: string; status: string };

/** Home: the newest saved lab report, prescription and check-up — each opens the full record. */
export function LatestResults({ language, onNavigate, onOpenRecord }: {
  language: string; onNavigate: (tab: NavTab) => void; onOpenRecord: (id: string) => void;
}) {
  const t = ui(language);
  const [records, setRecords] = useState<SavedRecord[] | null>(null);
  const [rendered, setRendered] = useState<{ id: string; lang: string; r: RenderedRecord } | null>(null);

  useEffect(() => {
    const load = () => { void storage.records.list().then(setRecords); };
    load();
    return storage.subscribe(load);
  }, []);

  const report = records?.find((r) => r.type === 'report');
  const rx = records?.find((r) => r.type === 'prescription');
  const checkup = records?.find((r) => r.type === 'checkup' && r.data.urgency);

  // test names in the current language (English names are shown until then, or if the server is not reachable)
  useEffect(() => {
    if (!report) return;
    let alive = true;
    api.renderRecord('report', report.data, language)
      .then((r) => { if (alive) setRendered({ id: report.id, lang: language, r }); })
      .catch(() => { /* English names */ });
    return () => { alive = false; };
  }, [report?.id, language]); // eslint-disable-line react-hooks/exhaustive-deps -- a saved record never changes

  if (!records) return <section className="card min-h-[8rem] p-5" aria-busy="true" />;

  const tests: ReportTest[] = rendered && report && rendered.id === report.id && rendered.lang === language
    ? (rendered.r.test_results ?? []) as ReportTest[]
    : (report?.data.tests ?? []).map((x) => ({ name: x.name, value: x.value, unit: x.unit, status: x.status }));
  const outside = tests.filter((x) => x.status !== 'NORMAL');
  const meds = (rx?.data.medicines ?? []).map((m) => m.brandName || m.genericName).filter(Boolean);
  const level = checkup?.data.urgency;

  const item = (rec: SavedRecord, icon: ReactNode, title: string, children: ReactNode) => (
    <li key={rec.id}>
      <button onClick={() => onOpenRecord(rec.id)} aria-label={`${title} — ${t.recOpen}`}
        className="group flex w-full items-start gap-3 rounded-lg border border-line p-4 text-start transition-colors hover:border-slate-300 hover:bg-page">
        <span className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand">{icon}</span>
        <span className="min-w-0 flex-1 space-y-1.5">
          <span className="flex flex-wrap items-baseline justify-between gap-x-2">
            <span className="font-semibold text-ink">{title}</span>
            <span className="text-sm text-muted">{savedDate(rec.createdAt, language)}</span>
          </span>
          {children}
        </span>
        <ChevronRight size={18} className="mt-1 flex-shrink-0 text-muted rtl:rotate-180" />
      </button>
    </li>
  );

  return (
    <section className="card space-y-4 p-5" aria-labelledby="home-latest">
      <h2 id="home-latest" className="flex items-center gap-2 text-lg font-semibold text-ink"><FileText size={20} className="text-brand" /> {t.homeLatestTitle}</h2>

      {!report && !rx && !checkup ? (
        <div className="space-y-3 rounded-lg bg-page p-4">
          <p className="text-base text-ink">{t.homeLatestEmpty}</p>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => onNavigate('scanner')} className="btn-primary btn-sm"><Upload size={16} /> {t.recUpload}</button>
            <button onClick={() => onNavigate('predictor')} className="btn-secondary btn-sm"><Stethoscope size={16} /> {t.recStartCheckup}</button>
          </div>
        </div>
      ) : (
        <ul className="space-y-3">
          {report && (
            item(report, <FlaskConical size={18} />, t.recTypeReport, <>
              {outside.length === 0 ? (
                <span className="flex flex-wrap items-center gap-2 text-sm text-muted">
                  <span className="chip-ok"><CheckCircle2 size={14} /> {t.homeInRange}</span> {fmt(t.homeAllInRange, { n: tests.length })}
                </span>
              ) : (
                <span className="block space-y-1.5">
                  <span className="block text-sm text-muted">{fmt(t.homeOutsideCount, { n: outside.length })}</span>
                  {outside.slice(0, 4).map((x) => (
                    <span key={x.name} className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
                      <span className="text-[15px] text-ink">{x.displayName ?? x.name}</span>
                      <span className="flex items-center gap-2">
                        <span dir="ltr" className="font-mono text-sm text-ink">{x.value} {x.unit}</span>
                        <span className={x.status === 'CRITICAL' ? 'chip-crit' : 'chip-attn'}>
                          {x.status === 'CRITICAL' ? <AlertTriangle size={14} /> : <CircleAlert size={14} />} {t.statusOutside}
                        </span>
                      </span>
                    </span>
                  ))}
                  {outside.length > 4 && <span className="block text-sm text-muted">{fmt(t.homeMoreItems, { n: outside.length - 4 })}</span>}
                </span>
              )}
            </>)
          )}
          {rx && (
            item(rx, <Pill size={18} />, t.recTypePrescription, <>
              <span dir="auto" className="block text-[15px] text-ink">{meds.slice(0, 3).join(', ')}</span>
              {meds.length > 3 && <span className="block text-sm text-muted">{fmt(t.homeMoreItems, { n: meds.length - 3 })}</span>}
            </>)
          )}
          {checkup && level && (
            item(checkup, <Stethoscope size={18} />, t.recTypeCheckup, <>
              <span className={level === 'emergency' ? 'chip-crit' : level === 'doctor' ? 'chip-attn' : 'chip-ok'}>
                {level === 'emergency' ? t.hcUrgEmergency : level === 'doctor' ? t.hcUrgDoctor : t.hcUrgHome}
              </span>
            </>)
          )}
        </ul>
      )}
    </section>
  );
}
