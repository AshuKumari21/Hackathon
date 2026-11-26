import { useEffect, useRef, useState } from 'react';
import { Upload, Camera, FileText, Loader2, Pill, FlaskConical, ScanText, ListChecks, X, AlertTriangle, CircleAlert, HelpCircle, BellRing, Check, FolderPlus } from 'lucide-react';
import { api, errorText, fileToBase64, type AiMode, type DocumentResult, type TestResult } from '../lib/api';
import { fmt, ui } from '../lib/i18n';
import { documentRecord, storage, type SavedMedicine } from '../lib/storage';
import { stopSpeaking } from '../lib/voice';
import { ReadAloudButton } from './ReadAloud';
import { Disclaimer, ErrorNote, SectionTitle, StatusChip } from './ui';

type Hint = 'auto' | 'prescription' | 'report';
type Tab = 'summary' | 'medicines' | 'tests' | 'text';

function parseRange(ref: string): [number | null, number | null] {
  const clean = ref.replace(/,/g, '');
  const m = clean.match(/(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)/);
  if (m) return [parseFloat(m[1]), parseFloat(m[2])];
  const lt = clean.match(/<\s*(\d+(?:\.\d+)?)/);
  if (lt) return [0, parseFloat(lt[1])];
  const gt = clean.match(/>\s*(\d+(?:\.\d+)?)/);
  if (gt) return [parseFloat(gt[1]), null];
  return [null, null];
}

/** Shows where the value sits relative to the reference range: the shaded band is the normal range.
 *  Always drawn low → high from left to right (dir="ltr"), also in right-to-left languages. */
function RangeBar({ t }: { t: TestResult }) {
  let [lo, hi] = parseRange(t.referenceRange);
  const v = t.numericValue;
  if (v == null || (lo == null && hi == null)) return null;
  if (t.name === 'Platelet Count' || t.name === 'WBC Count') {
    if (lo != null && lo < 2000) lo *= lo < 10 ? 100000 : 1000;
    if (hi != null && hi < 2000) hi *= hi < 10 ? 100000 : 1000;
  }
  const L = lo ?? 0, H = hi ?? (lo! * 2);
  const span = Math.max(H - L, 1e-9);
  const min = L - span * 0.5, max = H + span * 0.5;
  const pos = Math.min(100, Math.max(0, ((v - min) / (max - min)) * 100));
  const bandL = ((L - min) / (max - min)) * 100, bandW = ((H - L) / (max - min)) * 100;
  const color = t.status === 'NORMAL' ? 'bg-ok' : t.status === 'CRITICAL' ? 'bg-crit' : 'bg-attn';
  return (
    <div dir="ltr" className="relative mt-3 h-2 w-full rounded-full bg-slate-100" aria-hidden>
      <div className="absolute inset-y-0 rounded-full bg-ok/20" style={{ left: `${bandL}%`, width: `${bandW}%` }} />
      <div className={`absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white shadow ${color}`} style={{ left: `${pos}%` }} />
    </div>
  );
}

export function DocumentAnalyzer({ language, mode, onCreateReminders }: {
  language: string; mode: AiMode; onCreateReminders?: (meds: SavedMedicine[]) => void;
}) {
  const t = ui(language);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [hint, setHint] = useState<Hint>('auto');
  const [result, setResult] = useState<DocumentResult | null>(null);
  const [savedFor, setSavedFor] = useState<DocumentResult | null>(null); // the result already saved to records
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>('summary');
  const [drag, setDrag] = useState(false);
  const [hoverBox, setHoverBox] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const camRef = useRef<HTMLInputElement>(null);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); stopSpeaking(); }, [preview]);

  function choose(f: File) {
    if (f.size > 12 * 1024 * 1024) { setError(t.errTooLarge); return; }
    setFile(f);
    setResult(null);
    setError(null);
    setPreview(f.type.startsWith('image/') ? URL.createObjectURL(f) : null);
  }

  async function analyze() {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const b64 = await fileToBase64(file);
      const r = await api.analyzeDocument(b64, file.type || 'image/jpeg', language, hint, mode);
      setResult(r);
      setTab(r.medicines.length && !r.test_results.length ? 'medicines' : 'summary');
    } catch (e) {
      setError(errorText(e, t));
    } finally {
      setBusy(false);
    }
  }

  // The server writes the result in the chosen language: when the language changes, analyse the same file again so
  // the result on screen follows it. (Latest-ref pattern: the effect always calls the current analyze().)
  const analyzeRef = useRef(analyze);
  useEffect(() => { analyzeRef.current = analyze; });
  const shownLang = useRef(language);
  useEffect(() => {
    if (shownLang.current === language) return;
    shownLang.current = language;
    if (result && file && !busy) analyzeRef.current();
  }, [language, result, file, busy]);

  // the result as plain text for read-aloud (the server wrote it in `language`)
  const spoken = result ? [result.overall_summary.plainLanguageOverview, result.overall_summary.safetyAlert,
    ...result.medicines.map((m) => [m.brandName, m.dosage, m.frequency, m.timing, m.duration].filter(Boolean).join(', '))]
    .filter(Boolean).join('. ') : '';

  const boxes = result ? [...result.medicines, ...result.test_results].map((x) => x.boundingBox).filter((b): b is NonNullable<typeof b> => !!b && b.page === 1) : [];
  const tabs: { id: Tab; label: string; icon: typeof Pill; count?: number; show: boolean }[] = [
    { id: 'summary', label: t.daTabSummary, icon: ListChecks, show: true },
    { id: 'medicines', label: t.daTabMedicines, icon: Pill, count: result?.medicines.length, show: !!result?.medicines.length },
    { id: 'tests', label: t.daTabTests, icon: FlaskConical, count: result?.test_results.length, show: !!result?.test_results.length },
    { id: 'text', label: t.daTabText, icon: ScanText, show: true },
  ];
  const details = result ? [result.patient_info.name, result.patient_info.age && fmt(t.daYears, { n: result.patient_info.age }), result.patient_info.gender, result.doctor_info.doctorName, result.doctor_info.date || result.patient_info.date].filter(Boolean).join(' · ') : '';

  return (
    <div className="space-y-6">
      <SectionTitle icon={<FileText />} title={t.documents} desc={t.daDesc} />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        {/* Left: upload + preview */}
        <section className="card min-w-0 space-y-4 p-5 sm:p-6">
          {!file ? (
            <div
              onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
              onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files?.[0]; if (f) choose(f); }}
              className={`flex min-h-[320px] flex-col items-center justify-center gap-5 rounded-xl border-2 border-dashed p-6 text-center transition-colors ${drag ? 'border-brand bg-brand-tint' : 'border-line bg-page'}`}
            >
              <span className="flex h-14 w-14 items-center justify-center rounded-full bg-white text-brand shadow-raised"><Upload /></span>
              <div className="space-y-1">
                <p className="text-lg font-semibold text-ink">{t.dropFile}</p>
                <p className="text-[15px] text-muted">{t.orBrowse} · JPG, PNG, PDF · {t.daUpTo}</p>
              </div>
              <div className="flex flex-wrap justify-center gap-2">
                <button onClick={() => inputRef.current?.click()} className="btn-primary"><FileText /> {t.daChooseFile}</button>
                <button onClick={() => camRef.current?.click()} className="btn-secondary"><Camera /> {t.takePhoto}</button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <p dir="auto" className="truncate font-medium text-ink">{file.name}</p>
                  <p className="text-sm text-muted">{(file.size / 1024).toFixed(0)} KB</p>
                </div>
                <button onClick={() => { setFile(null); setResult(null); setPreview(null); setError(null); }} className="btn-ghost" aria-label={t.daRemoveFile}><X /></button>
              </div>
              <div dir="ltr" className="relative overflow-hidden rounded-xl border border-line bg-white">
                {preview ? (
                  <>
                    <img src={preview} alt={t.daUploadedAlt} className="block w-full" />
                    {boxes.map((b) => (
                      <div key={b.id} title={b.label}
                        className={`absolute rounded-sm border-2 transition-colors ${hoverBox === b.label ? 'border-brand bg-brand/20' : b.type === 'medicine' ? 'border-brand/70 bg-brand/5' : 'border-ok/70 bg-ok/5'}`}
                        style={{ left: `${b.x - 0.5}%`, top: `${b.y - 0.4}%`, width: `${b.width + 1}%`, height: `${b.height + 0.8}%` }} />
                    ))}
                  </>
                ) : (
                  <div className="flex h-48 flex-col items-center justify-center gap-2 bg-page text-muted"><FileText size={40} /> PDF</div>
                )}
              </div>
              <fieldset>
                <legend className="label mb-2">{t.daWhatIsThis}</legend>
                <div className="grid grid-cols-3 gap-1 rounded-lg border border-line bg-page p-1">
                  {([['auto', t.autoDetect], ['prescription', t.prescription], ['report', t.report]] as [Hint, string][]).map(([id, label]) => (
                    <button key={id} onClick={() => setHint(id)} aria-pressed={hint === id}
                      className={`min-h-[40px] rounded-md px-1 text-sm font-medium leading-tight transition-colors ${hint === id ? 'bg-white text-ink shadow-sm ring-1 ring-line' : 'text-muted hover:text-ink'}`}>{label}</button>
                  ))}
                </div>
              </fieldset>
              <button onClick={analyze} disabled={busy} className="btn-primary w-full">
                {busy ? <><Loader2 className="animate-spin" /> {t.daReading}</> : <><ScanText /> {t.daExplain}</>}
              </button>
              {busy && <p className="text-center text-sm text-muted">{t.daFewSeconds}</p>}
            </div>
          )}
          <input ref={inputRef} type="file" accept="image/*,application/pdf" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) choose(f); }} />
          <input ref={camRef} type="file" accept="image/*" capture="environment" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) choose(f); }} />
          {error && <ErrorNote message={error} onRetry={file ? analyze : undefined} retryLabel={t.retry} />}
        </section>

        {/* Right: results */}
        <section className="card min-h-[320px] min-w-0 p-5 sm:p-6" aria-live="polite">
          {!result ? (
            <div className="flex h-full min-h-[280px] flex-col items-center justify-center gap-3 text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-full bg-page text-muted"><ScanText /></span>
              <p className="max-w-sm text-base text-muted">{t.daEmpty}</p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <h2 className="text-xl font-bold text-ink">{result.document_type_label}</h2>
                  {details && <p dir="auto" className="mt-0.5 text-[15px] text-muted">{details}</p>}
                </div>
                <ReadAloudButton key={`${language}:${spoken.length}:${spoken.slice(0, 40)}`} text={spoken} lang={language} uiLang={language}
                  className="btn-secondary btn-sm" />
              </div>
              <div className="flex flex-wrap gap-2">
                {/* the result only — never the image */}
                <button onClick={() => { const r = documentRecord(result, result.document_type_label_en); void storage.records.add(r.type, r.data).then(() => setSavedFor(result)); }}
                  disabled={savedFor === result} className="btn-secondary btn-sm min-h-[40px]">
                  {savedFor === result ? <><Check size={16} /> {t.recSaved}</> : <><FolderPlus size={16} /> {t.recSave}</>}
                </button>
                {result.is_prescription && result.medicines.length > 0 && onCreateReminders && (
                  <button onClick={() => onCreateReminders(result.medicines as SavedMedicine[])} className="btn-secondary btn-sm min-h-[40px]">
                    <BellRing size={16} /> {t.recCreateReminders}
                  </button>
                )}
              </div>

              {result.is_low_confidence && (
                <div className="flex items-start gap-3 rounded-xl border border-attn/25 bg-attn-tint p-4 text-[15px] text-ink">
                  <CircleAlert className="mt-0.5 flex-shrink-0 text-attn" />
                  {t.daLowConf}
                </div>
              )}
              {result.overall_summary.safetyAlert && (
                <div role="alert" className="flex items-start gap-3 rounded-xl border border-crit/30 bg-crit-tint p-4 font-semibold text-crit">
                  <AlertTriangle className="mt-0.5 flex-shrink-0" /> {result.overall_summary.safetyAlert}
                </div>
              )}

              <div role="tablist" className="-mx-1 flex gap-1 overflow-x-auto border-b border-line px-1">
                {tabs.filter((x) => x.show).map((x) => (
                  <button key={x.id} role="tab" aria-selected={tab === x.id} onClick={() => setTab(x.id)}
                    className={`-mb-px flex min-h-[44px] items-center gap-2 whitespace-nowrap border-b-2 px-3 text-[15px] font-medium ${tab === x.id ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink'}`}>
                    <x.icon size={18} /> {x.label}{x.count != null && <span className="rounded-full bg-page px-1.5 text-xs text-muted">{x.count}</span>}
                  </button>
                ))}
              </div>

              {tab === 'summary' && (
                <div className="space-y-5">
                  <p dir="auto" className="text-base text-ink regional-text">{result.overall_summary.plainLanguageOverview}</p>
                  {result.is_lab_report && (
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="rounded-xl bg-ok-tint p-3"><div className="text-2xl font-bold text-ok">{result.overall_summary.withinRangeCount}</div><div className="text-sm text-ink">{t.statusNormal}</div></div>
                      <div className="rounded-xl bg-attn-tint p-3"><div className="text-2xl font-bold text-attn">{result.overall_summary.needsAttentionCount}</div><div className="text-sm text-ink">{t.statusOutside}</div></div>
                      <div className="rounded-xl bg-crit-tint p-3"><div className="text-2xl font-bold text-crit">{result.overall_summary.importantCount}</div><div className="text-sm text-ink">{t.statusFar}</div></div>
                    </div>
                  )}
                  {result.overall_summary.whatStandsOut.length > 0 && (
                    <div>
                      <h3 className="mb-2 text-base font-semibold text-ink">{t.daStandsOut}</h3>
                      <ul className="space-y-2">
                        {result.overall_summary.whatStandsOut.map((s, i) => (
                          <li key={i} className="flex gap-3 text-[15px]">
                            <span className={`mt-2 h-2 w-2 flex-shrink-0 rounded-full ${s.level === 'critical' ? 'bg-crit' : s.level === 'attention' ? 'bg-attn' : 'bg-ok'}`} />
                            <span dir="auto" className="text-ink regional-text">{s.text}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {result.doctor_questions.length > 0 && (
                    <div className="rounded-xl bg-page p-4">
                      <h3 className="mb-2 text-base font-semibold text-ink">{t.daAskDoctor}</h3>
                      <ul className="space-y-1.5 text-[15px] text-ink regional-text">
                        {result.doctor_questions.map((q) => <li key={q} dir="auto" className="flex gap-2"><HelpCircle size={18} className="mt-0.5 flex-shrink-0 text-brand" />{q}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {tab === 'medicines' && (
                <ul className="space-y-3">
                  {result.medicines.map((m) => (
                    <li key={m.id} onMouseEnter={() => setHoverBox(m.genericName)} onMouseLeave={() => setHoverBox(null)} className="rounded-xl border border-line p-4">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex min-w-0 items-start gap-3">
                          <span className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand"><Pill size={18} /></span>
                          <div className="min-w-0">
                            <div className="font-semibold text-ink">{m.brandName}</div>
                            {m.genericName && m.genericName !== m.brandName && <div className="text-sm text-muted">{m.genericName}</div>}
                          </div>
                        </div>
                        {m.confidence < 0.8 && <span className="chip-attn"><CircleAlert size={14} /> {t.daDoubleCheck}</span>}
                      </div>
                      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-[15px] sm:grid-cols-4">
                        {[[t.daDose, m.dosage], [t.daHowOften, m.frequency], [t.daWhen, m.timing], [t.daForHowLong, m.duration]].map(([k, v]) => (
                          <div key={k} className="min-w-0"><dt className="text-sm text-muted">{k}</dt><dd className="font-medium text-ink">{v || '—'}</dd></div>
                        ))}
                      </dl>
                      {(m.commonUse || m.specialInstructions) && (
                        <div className="mt-4 space-y-1 border-t border-line pt-3 text-sm text-muted">
                          {m.commonUse && <p><span className="font-medium text-ink">{t.daCommonlyUsed}:</span> {m.commonUse}</p>}
                          {m.specialInstructions && <p><span className="font-medium text-ink">{t.daKeepInMind}:</span> {m.specialInstructions}</p>}
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}

              {tab === 'tests' && (
                <ul className="divide-y divide-line">
                  {result.test_results.map((x) => (
                    <li key={x.id} onMouseEnter={() => setHoverBox(x.name)} onMouseLeave={() => setHoverBox(null)} className="py-4 first:pt-1">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-ink">{x.displayName ?? x.name}</span>
                        <div className="flex flex-wrap items-center gap-2">
                          <span dir="ltr" className="tabular text-[15px] font-semibold text-ink">{x.value} <span className="font-normal text-muted">{x.unit}</span></span>
                          <StatusChip status={x.status} lang={language} />
                        </div>
                      </div>
                      <RangeBar t={x} />
                      <div className="mt-2 flex flex-wrap justify-between gap-2 text-sm text-muted">
                        <span dir="auto" className="regional-text">{x.explanation}</span>
                        <span>{t.daNormalRange}: <span dir="ltr">{x.referenceRange}</span>{x.valueSuspect ? ` · ${t.daRecheck}` : ''}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              {tab === 'text' && (
                <div className="space-y-2">
                  <p className="text-sm text-muted">{t.daTextIntro}</p>
                  <pre dir="auto" className="max-h-[420px] overflow-auto whitespace-pre-wrap rounded-xl border border-line bg-page p-4 font-mono text-sm leading-relaxed text-ink">{result.raw_ocr_text || '—'}</pre>
                </div>
              )}

              <Disclaimer lang={language} />
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
