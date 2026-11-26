import { FlaskConical, ShieldAlert, Trophy } from 'lucide-react';
import { pct, type ClassScores, type Metrics, type TabularMetrics, type TabularRun } from '../lib/api';
import { fmt, type Strings } from '../lib/i18n';

// Model, metric and class names stay in English on the review page (as in the rest of Model insights).
const MODEL_LABEL: Record<string, string> = {
  logistic_regression: 'Logistic Regression', random_forest: 'Random Forest', xgboost: 'XGBoost',
};

function Section({ title, desc, icon, tone = 'default', children }: {
  title: string; desc?: string; icon: React.ReactNode; tone?: 'default' | 'research'; children: React.ReactNode;
}) {
  return (
    <section className={`glass-panel space-y-4 p-5 ${tone === 'research' ? 'border-attn/40' : ''}`}>
      <div className="flex items-start gap-3">
        <span className={`flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg ${tone === 'research' ? 'bg-attn-tint text-attn' : 'bg-brand-tint text-brand'}`}>{icon}</span>
        <div className="min-w-0">
          <h3 className="text-base font-semibold text-ink">{title}</h3>
          {desc && <p className="mt-0.5 text-xs text-muted">{desc}</p>}
        </div>
      </div>
      {children}
    </section>
  );
}

const th = 'pb-2 text-start text-xs font-medium text-muted';
const td = 'py-2 pe-3 font-mono text-[13px] text-ink';

function RunRow({ name, r, selected, label }: { name: string; r: TabularRun; selected: boolean; label?: string }) {
  return (
    <tr>
      {label !== undefined && <td className="py-2 pe-3 text-[13px] text-muted">{label}</td>}
      <td className="py-2 pe-3 text-[13px] text-ink">
        <span className="flex items-center gap-1.5">{selected && <Trophy className="h-3.5 w-3.5 text-amber-600" />}{MODEL_LABEL[name] ?? name}</span>
      </td>
      <td className={td}>{pct(r.accuracy, 1)}</td>
      <td className={td}>{r.f1.toFixed(3)}</td>
      <td className={td}>{r.precision.toFixed(3)}</td>
      <td className={td}>{r.recall.toFixed(3)}</td>
      <td className={td}>{r.cv_macro_f1_train != null ? r.cv_macro_f1_train.toFixed(3) : '—'}</td>
    </tr>
  );
}

const RunHead = ({ t, withSet }: { t: Strings; withSet?: boolean }) => (
  <thead>
    <tr>
      {withSet && <th className={th}>{t.adFeatureSet}</th>}
      <th className={th}>{t.adColModel}</th><th className={th}>Accuracy</th><th className={th}>Macro F1</th>
      <th className={th}>Precision</th><th className={th}>Recall</th><th className={th}>CV macro F1 (train)</th>
    </tr>
  </thead>
);

function PerClass({ m, t, names }: { m: TabularMetrics; t: Strings; names?: Record<string, string> }) {
  const rows = Object.entries(m.selected.test.per_class)
    .filter(([k, v]) => typeof v === 'object' && !['macro avg', 'weighted avg'].includes(k)) as [string, ClassScores][];
  return (
    <div className="space-y-2">
      <div className="label">{t.adPerClass}</div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead><tr><th className={th}>Class</th><th className={th}>Precision</th><th className={th}>Recall</th><th className={th}>F1</th><th className={th}>n</th></tr></thead>
          <tbody className="divide-y divide-line">
            {rows.map(([k, v]) => (
              <tr key={k}>
                <td className="py-2 pe-3 text-[13px] text-ink">{names?.[k] ?? k}</td>
                <td className={td}>{v.precision.toFixed(3)}</td><td className={td}>{v.recall.toFixed(3)}</td>
                <td className={td}>{v['f1-score'].toFixed(3)}</td><td className={td}>{v.support}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function DataChecks({ m, t }: { m: TabularMetrics; t: Strings }) {
  const d = m.dataset;
  const single = Object.entries(m.leakage.single_column_macro_f1).sort((a, b) => b[1] - a[1]).slice(0, 6);
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <div className="surface-sunk space-y-1 p-4 text-xs text-muted">
        <div className="label mb-1">{t.adTrainingData}</div>
        <p>{d.name} · {d.licence}</p>
        <p className="font-mono">rows {d.rows_raw.toLocaleString()} → {d.rows.toLocaleString()} (duplicates removed {d.duplicate_rows_removed}, missing values {d.missing_values})</p>
        <p className="font-mono">train {d.train.toLocaleString()} · test {d.test.toLocaleString()} — {d.split}</p>
        <p className="font-mono">{Object.entries(d.class_balance).map(([k, v]) => `${k} ${v}`).join(' · ')}</p>
      </div>
      <div className="surface-sunk space-y-1 p-4 text-xs text-muted">
        <div className="label mb-1">{t.adLeakage}</div>
        <p className="font-mono">identical rows in train and test: {d.identical_feature_rows_in_train_and_test} · same values, different label: {d.same_features_different_label_rows}</p>
        <p className="font-mono">one column alone (macro F1): {single.map(([k, v]) => `${k} ${v.toFixed(2)}`).join(' · ')}</p>
        <p>{m.leakage.finding}</p>
      </div>
    </div>
  );
}

/** Anemia CBC model: comparison over three feature sets (one shows the leakage), per-class results, patient-note rule. */
export function AnemiaInsights({ m, t }: { m: NonNullable<Metrics['anemia']>; t: Strings }) {
  const setLabel: Record<string, string> = { all_columns: t.adSetAll, cbc_all: t.adSetCbc, deployed_cbc: t.adSetDeployed };
  const note = m.patient_note;
  return (
    <Section title={t.adAnemiaTitle} desc={fmt(t.adAnemiaDesc, { n: m.dataset.rows_raw.toLocaleString() })} icon={<FlaskConical size={18} />}>
      <div className="overflow-x-auto">
        <table className="w-full">
          <RunHead t={t} withSet />
          <tbody className="divide-y divide-line">
            {Object.entries(m.comparison).flatMap(([set, runs]) => Object.entries(runs).map(([name, r], i) => (
              <RunRow key={`${set}-${name}`} name={name} r={r} label={i === 0 ? setLabel[set] ?? set : ''}
                selected={set === (m.selected.feature_set ?? 'deployed_cbc') && name === m.selected.model} />
            )))}
          </tbody>
        </table>
      </div>
      <PerClass m={m} t={t} names={m.classes} />
      {note.threshold != null && note.precision != null && (
        <p className="rounded-lg bg-brand-tint/60 p-3 text-xs text-ink">
          {fmt(t.adAnemiaNoteRule, { th: note.threshold.toFixed(2), p: pct(note.precision, 1), r: pct(note.recall, 1) })}
        </p>
      )}
      <DataChecks m={m} t={t} />
    </Section>
  );
}

/** Cancer model — research only: metrics for reviewers, never used for patients. */
export function CancerResearch({ m, t }: { m: Metrics['cancer']; t: Strings }) {
  return (
    <Section tone="research" title={t.adResearchTitle} icon={<ShieldAlert size={18} />}
      desc={m ? fmt(t.adCancerDesc, { n: m.dataset.rows_raw.toLocaleString() }) : undefined}>
      <p className="rounded-lg border border-attn/30 bg-attn-tint p-3 text-sm font-medium text-ink">{t.adCancerNote}</p>
      {!m ? <p className="text-sm text-muted">{t.adCancerMissing}</p> : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full">
              <RunHead t={t} />
              <tbody className="divide-y divide-line">
                {Object.entries(m.comparison).map(([name, r]) => <RunRow key={name} name={name} r={r} selected={name === m.selected.model} />)}
              </tbody>
            </table>
          </div>
          <PerClass m={m} t={t} />
          <DataChecks m={m} t={t} />
        </>
      )}
    </Section>
  );
}
