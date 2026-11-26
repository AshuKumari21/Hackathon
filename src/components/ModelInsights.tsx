import { useEffect, useMemo, useState } from 'react';
import { RefreshCw, Trophy } from 'lucide-react';
import { api, pct, type DiseaseInfo, type Metrics, type SystemStats } from '../lib/api';
import { fmt, ui, type Strings } from '../lib/i18n';
import { ErrorNote, SectionTitle, Stat } from './ui';
import { AnemiaInsights, CancerResearch } from './ModelInsightsExtra';

const MODEL_LABEL: Record<string, string> = {
  logistic_regression: 'Logistic Regression', linear_svm: 'Linear SVM', random_forest: 'Random Forest', xgboost: 'XGBoost',
};
// Model, dataset and metric names stay in English; everything else comes from the translation files.
const sourceLabels = (t: Strings): Record<string, string> => ({ kaggle: 'Kaggle Disease-Symptom', symptom2disease: 'Symptom2Disease', knowledge: t.adSrcKnowledge });
// language names in their own script, readable in every interface language
const LANG_LABEL: Record<string, string> = { en: 'English', hi: 'हिन्दी', hinglish: 'Hinglish' };

function Bar({ value, cls = 'bg-brand', max = 1 }: { value: number; cls?: string; max?: number }) {
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
      <div className={`h-full rounded-full ${cls}`} style={{ width: `${Math.max(1, (value / max) * 100)}%` }} />
    </div>
  );
}

function Panel({ title, desc, children, right }: { title: string; desc?: string; children: React.ReactNode; right?: React.ReactNode }) {
  return (
    <section className="glass-panel space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-ink">{title}</h3>
          {desc && <p className="mt-0.5 text-xs text-muted">{desc}</p>}
        </div>
        {right}
      </div>
      {children}
    </section>
  );
}

function ConfusionMatrix({ labels, matrix, names, t }: { labels: string[]; matrix: number[][]; names: Record<string, string>; t: Strings }) {
  const [hover, setHover] = useState<{ r: number; c: number } | null>(null);
  const max = Math.max(...matrix.flat());
  const n = labels.length;
  return (
    <div className="space-y-3">
      <div className="overflow-x-auto">
        <div className="inline-grid gap-px rounded-lg bg-slate-100 p-px" style={{ gridTemplateColumns: `repeat(${n}, minmax(14px, 18px))` }} onMouseLeave={() => setHover(null)}>
          {matrix.map((row, r) => row.map((v, c) => {
            const a = v === 0 ? 0 : 0.15 + 0.85 * (v / max);
            const diag = r === c;
            const active = hover && (hover.r === r || hover.c === c);
            return (
              <div key={`${r}-${c}`} onMouseEnter={() => setHover({ r, c })}
                className="aspect-square"
                style={{ background: v === 0 ? (active ? '#E3E8EF' : '#F7F9FB') : diag ? `rgba(11,122,107,${a})` : `rgba(185,28,28,${Math.max(a, 0.55)})` }} />
            );
          }))}
        </div>
      </div>
      <p className="min-h-[1.25rem] text-xs text-muted">
        {hover
          ? fmt(t.adCmHover, { actual: names[labels[hover.r]] ?? labels[hover.r], predicted: names[labels[hover.c]] ?? labels[hover.c], n: matrix[hover.r][hover.c] })
          : t.adCmHint}
      </p>
    </div>
  );
}

export function ModelInsights({ language }: { language: string }) {
  const t = ui(language);
  const [m, setM] = useState<Metrics | null>(null);
  const [stats, setStats] = useState<SystemStats | null>(null);
  const [diseases, setDiseases] = useState<DiseaseInfo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [sort, setSort] = useState<'f1' | 'name' | 'support'>('f1');

  const load = async () => {
    setError(null);
    try {
      const [mm, dd] = await Promise.all([api.metrics(), api.diseases(language)]);
      setM(mm); setDiseases(dd);
    } catch (e) { setError((e as Error).message); }
  };
  const loadStats = async () => { try { setStats(await api.stats()); } catch { /* shown via status bar */ } };

  // one effect (as before): load metrics + live stats, poll the stats; re-runs when the language changes so the
  // disease names follow it
  useEffect(() => { load(); loadStats(); const id = setInterval(loadStats, 10000); return () => clearInterval(id); }, [language]); // eslint-disable-line react-hooks/exhaustive-deps

  const names = useMemo(() => Object.fromEntries(diseases.map((d) => [d.id, d.display_name ?? d.name])), [diseases]);
  const SOURCE_LABEL = sourceLabels(t);
  const MODULE_LABEL: Record<string, string> = { chat: t.assistant, disease: t.predictor, document: t.documents, prescription: t.documents };
  const publicSet = useMemo(() => new Set(diseases.filter((d) => d.public_dataset).map((d) => d.id)), [diseases]);
  const d = m?.disease;
  const best = d?.comparison.find((r) => r.model === d.selected_model);
  const perClass = useMemo(() => {
    if (!d) return [];
    const rows = Object.entries(d.per_class).map(([id, v]) => ({ id, ...v }));
    if (sort === 'f1') rows.sort((a, b) => a['f1-score'] - b['f1-score']);
    if (sort === 'name') rows.sort((a, b) => (names[a.id] ?? a.id).localeCompare(names[b.id] ?? b.id));
    if (sort === 'support') rows.sort((a, b) => b.support - a.support);
    return rows;
  }, [d, sort, names]);

  if (error) return <ErrorNote message={error} onRetry={load} retryLabel={t.retry} />;
  if (!m || !d || !best) return <div className="glass-panel p-8 text-center text-sm text-muted">{t.adLoading}</div>;

  const totalRows = d.dataset.rows;

  return (
    <div className="space-y-6">
      <SectionTitle title={t.adTabMetrics} desc={t.adMetricsDesc}
        right={<span className="text-xs text-muted">{fmt(t.adTrained, { date: d.trained_at })}</span>} />

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Stat label={t.adSelectedModel} value={<span className="text-lg">{MODEL_LABEL[d.selected_model]}</span>} hint={t.adSelectedHint} />
        <Stat label={t.adTestAccuracy} value={pct(best.accuracy, 1)} hint={fmt(t.adHeldOut, { n: d.dataset.test })} />
        <Stat label="Macro F1" value={best.f1.toFixed(3)} hint={`P ${best.precision.toFixed(3)} · R ${best.recall.toFixed(3)}`} />
        <Stat label={t.adRealText} value={pct(best.accuracy_by_source.symptom2disease ?? 0, 1)} hint={t.adRealTextHint} />
        <Stat label={t.adDiseases} value={d.dataset.classes} hint={fmt(t.adTrainingRows, { n: totalRows.toLocaleString() })} />
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Panel title={t.adComparison} desc={t.adComparisonDesc}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-start text-xs text-muted">
                  <th className="pb-2 text-start font-medium">{t.adColModel}</th><th className="pb-2 text-start font-medium">Accuracy</th><th className="pb-2 text-start font-medium">F1</th>
                  <th className="pb-2 text-start font-medium">{t.adColRealText}</th><th className="pb-2 text-end font-medium">{t.adColTrain}</th><th className="pb-2 text-end font-medium">{t.adColPerQuery}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {[...d.comparison].sort((a, b) => b.f1 - a.f1).map((r) => (
                  <tr key={r.model} className={r.model === d.selected_model ? 'text-ink' : 'text-ink'}>
                    <td className="py-2.5 pe-3">
                      <span className="flex items-center gap-1.5">{r.model === d.selected_model && <Trophy className="h-3.5 w-3.5 text-amber-600" />}{MODEL_LABEL[r.model] ?? r.model}</span>
                    </td>
                    <td className="w-28 py-2.5 pe-3"><div className="tabular text-xs">{pct(r.accuracy, 1)}</div><Bar value={r.accuracy} cls={r.model === d.selected_model ? 'bg-brand' : 'bg-slate-400'} /></td>
                    <td className="py-2.5 pe-3 tabular font-mono text-xs">{r.f1.toFixed(3)}</td>
                    <td className="py-2.5 pe-3 tabular font-mono text-xs">{pct(r.accuracy_by_source.symptom2disease ?? 0, 1)}</td>
                    <td className="py-2.5 text-end tabular font-mono text-xs text-muted">{r.train_seconds}s</td>
                    <td className="py-2.5 text-end tabular font-mono text-xs text-muted">{r.inference_ms_per_sample} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {Object.entries(best.accuracy_by_language).map(([k, v]) => (
              <div key={k} className="surface-sunk p-3">
                <div className="label">{fmt(t.adLangAccuracy, { lang: LANG_LABEL[k] ?? k })}</div>
                <div className="mt-1 font-mono text-lg text-ink tabular">{pct(v, 1)}</div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title={t.adTrainingData} desc={d.dataset.split}>
          <div className="space-y-4">
            {([[t.adSource, d.dataset.by_source, SOURCE_LABEL], [t.adLanguage, d.dataset.by_language, LANG_LABEL]] as const).map(([title, obj, labels]) => (
              <div key={title}>
                <div className="label mb-2">{title}</div>
                <div className="flex h-3 overflow-hidden rounded-full">
                  {Object.entries(obj).map(([k, v], i) => (
                    <div key={k} title={`${labels[k] ?? k}: ${v}`} style={{ width: `${(v / totalRows) * 100}%` }}
                      className={['bg-brand', 'bg-ok', 'bg-amber-500', 'bg-slate-400'][i % 4]} />
                  ))}
                </div>
                <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
                  {Object.entries(obj).map(([k, v], i) => (
                    <span key={k} className="flex items-center gap-1.5">
                      <span className={`h-2 w-2 rounded-full ${['bg-brand', 'bg-ok', 'bg-amber-500', 'bg-slate-400'][i % 4]}`} />
                      {labels[k] ?? k} <span className="font-mono text-ink">{v.toLocaleString()}</span>
                    </span>
                  ))}
                </div>
              </div>
            ))}
            <div>
              <div className="label mb-2">{t.adConfVsCorrect}</div>
              <div className="space-y-2">
                {d.confidence_buckets.map((b) => (
                  <div key={b.range} className="grid grid-cols-[88px_1fr_88px] items-center gap-3 text-xs">
                    <span className="font-mono text-muted">{b.range}</span>
                    <Bar value={b.accuracy} cls={b.accuracy >= 0.95 ? 'bg-ok' : b.accuracy >= 0.8 ? 'bg-amber-500' : 'bg-crit'} />
                    <span className="text-end font-mono text-ink">{pct(b.accuracy)} · n={b.n}</span>
                  </div>
                ))}
              </div>
              <p className="mt-2 text-xs text-muted">{t.adConfNote}</p>
            </div>
          </div>
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <Panel title={t.adConfusion} desc={fmt(t.adConfusionDesc, { model: MODEL_LABEL[d.selected_model] ?? d.selected_model, n: d.dataset.test })}>
          <ConfusionMatrix labels={d.labels} matrix={d.confusion_matrix} names={names} t={t} />
        </Panel>

        <Panel title={t.adPerDisease} desc={t.adPerDiseaseDesc}
          right={
            <select value={sort} onChange={(e) => setSort(e.target.value as typeof sort)} className="glass-input w-auto py-1 text-xs" aria-label={t.adSortAria}>
              <option value="f1">{t.adSortWeakest}</option><option value="name">{t.adSortAz}</option><option value="support">{t.adSortMost}</option>
            </select>
          }>
          <div className="max-h-[420px] space-y-2 overflow-y-auto pe-1">
            {perClass.map((r) => (
              <div key={r.id} className="grid grid-cols-[1fr_96px_44px] items-center gap-3 text-xs">
                <span className="truncate text-ink">
                  {names[r.id] ?? r.id}
                  {!publicSet.has(r.id) && <span className="ms-1.5 rounded bg-slate-100 px-1 text-[10px] text-amber-600">KB</span>}
                </span>
                <Bar value={r['f1-score']} cls={r['f1-score'] >= 0.95 ? 'bg-brand' : r['f1-score'] >= 0.85 ? 'bg-amber-500' : 'bg-crit'} />
                <span className="text-end font-mono text-muted">{r['f1-score'].toFixed(2)}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {m.ocr && (
          <Panel title={t.adRxOcr} desc={fmt(t.adRxOcrDesc, { n: m.ocr.prescription_printed.samples })}>
            {([['Medicine recall', m.ocr.prescription_printed.medicine_recall], ['Medicine precision', m.ocr.prescription_printed.medicine_precision], ['Dosage accuracy', m.ocr.prescription_printed.dosage_accuracy], ['Frequency accuracy', m.ocr.prescription_printed.frequency_accuracy]] as [string, number][]).map(([k, v]) => (
              <div key={k} className="space-y-1"><div className="flex justify-between text-xs"><span className="text-muted">{k}</span><span className="font-mono text-ink">{pct(v, 1)}</span></div><Bar value={v} /></div>
            ))}
            <p className="text-xs text-muted">{t.adRxOcrNote}</p>
          </Panel>
        )}
        {m.ocr && (
          <Panel title={t.adLab} desc={fmt(t.adLabDesc, { n: m.ocr.lab_report_printed.tests_total, r: m.ocr.lab_report_printed.samples })}>
            {([['Test detection', m.ocr.lab_report_printed.test_detection_recall], ['Value read correctly', m.ocr.lab_report_printed.value_accuracy], ['In/out of range correct', m.ocr.lab_report_printed.status_accuracy]] as [string, number][]).map(([k, v]) => (
              <div key={k} className="space-y-1"><div className="flex justify-between text-xs"><span className="text-muted">{k}</span><span className="font-mono text-ink">{pct(v, 1)}</span></div><Bar value={v} cls="bg-ok" /></div>
            ))}
          </Panel>
        )}
        {m.medquad && (
          <Panel title={t.adQa} desc={fmt(t.adQaDesc, { n: m.medquad.qa_pairs.toLocaleString(), f: m.medquad.focuses.toLocaleString() })}>
            {([['Right topic, top-1', m.medquad.focus_match_top1], ['Right topic, top-3', m.medquad.focus_match_top3], ['Right topic, top-5', m.medquad.focus_match_top5]] as [string, number][]).map(([k, v]) => (
              <div key={k} className="space-y-1"><div className="flex justify-between text-xs"><span className="text-muted">{k}</span><span className="font-mono text-ink">{pct(v, 1)}</span></div><Bar value={v} cls="bg-amber-500" /></div>
            ))}
            {m.intent && <p className="text-xs text-muted">{fmt(t.adIntentNote, { acc: pct(m.intent.accuracy, 1), n: m.intent.samples.toLocaleString() })}</p>}
          </Panel>
        )}
      </div>

      {m.anemia && <AnemiaInsights m={m.anemia} t={t} />}
      <CancerResearch m={m.cancer} t={t} />

      <Panel title={t.adRouting} desc={t.adRoutingDesc}
        right={<button onClick={loadStats} className="btn-outline px-2.5 py-1 text-xs"><RefreshCw className="h-3.5 w-3.5" /> {t.adRefresh}</button>}>
        {!stats || Object.keys(stats.modules).length === 0 ? (
          <p className="text-sm text-muted">{t.adNoRequests}</p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Object.entries(stats.modules).map(([mod, s]) => (
              <div key={mod} className="surface-sunk space-y-2 p-4">
                <div className="flex items-baseline justify-between"><span className="text-sm font-semibold text-ink">{MODULE_LABEL[mod] ?? mod}</span><span className="font-mono text-xs text-muted">{fmt(t.adRequests, { n: s.total })}</span></div>
                <div className="flex h-2 overflow-hidden rounded-full bg-slate-100">
                  <div className="bg-ok" style={{ width: `${((s.local ?? 0) / s.total) * 100}%` }} />
                  <div className="bg-brand" style={{ width: `${((s.gemini ?? 0) / s.total) * 100}%` }} />
                </div>
                <div className="flex justify-between text-xs text-muted"><span>{fmt(t.adLocalCount, { n: s.local ?? 0 })}</span><span>Gemini {s.gemini ?? 0}</span></div>
                <div className="text-xs text-muted">{Object.entries(s.avg_latency_ms).map(([k, v]) => `${k} ${v} ms`).join(' · ')}</div>
              </div>
            ))}
          </div>
        )}
      </Panel>

      <section className="rounded-2xl border border-line p-5 text-sm text-muted">
        <h3 className="mb-2 font-semibold text-ink">{t.adReadCarefully}</h3>
        <ul className="list-disc space-y-1 ps-5">{d.notes.map((n) => <li key={n}>{n}</li>)}</ul>
      </section>
    </div>
  );
}
