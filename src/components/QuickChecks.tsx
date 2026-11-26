import { useState, type FormEvent } from 'react';
import { Activity, AlertTriangle, CheckCircle2, CircleAlert, Loader2 } from 'lucide-react';
import { api, errorText, invalidFields, type QuickCheckKind, type QuickCheckResult } from '../lib/api';
import { fmt, ui, type Strings } from '../lib/i18n';
import { EmergencyCallButtons } from './ui';

type Field = 'systolic' | 'diastolic' | 'value' | 'height_cm' | 'weight_kg';
type Tone = 'ok' | 'attn' | 'crit';

const FIELDS: Record<QuickCheckKind, { name: Field; unit: string }[]> = {
  bp: [{ name: 'systolic', unit: 'mmHg' }, { name: 'diastolic', unit: 'mmHg' }],
  sugar: [{ name: 'value', unit: 'mg/dL' }],
  bmi: [{ name: 'height_cm', unit: 'cm' }, { name: 'weight_kg', unit: 'kg' }],
};

const label = (f: string, t: Strings) => ({
  systolic: t.qcSystolic, diastolic: t.qcDiastolic, value: t.qcSugarValue, sugar: t.qcSugarValue, height_cm: t.qcHeight, weight_kg: t.qcWeight,
} as Record<string, string>)[f] ?? f;

/** Category key from the server -> words, colour and any extra advice. */
function describe(r: QuickCheckResult, t: Strings): { title: string; tone: Tone; advice?: string; urgent?: boolean } {
  if (r.check === 'bp') {
    switch (r.category) {
      case 'normal': return { title: t.qcBpNormal, tone: 'ok' };
      case 'elevated': return { title: t.qcBpElevated, tone: 'attn', advice: t.qcRecheck };
      case 'high_stage_1': return { title: t.qcBpStage1, tone: 'attn', advice: t.qcRecheck };
      case 'high_stage_2': return { title: t.qcBpStage2, tone: 'crit', advice: t.qcRecheck };
      default: return { title: t.qcBpUrgent, tone: 'crit', advice: t.qcBpUrgentMsg, urgent: true };
    }
  }
  if (r.check === 'sugar') {
    switch (r.category) {
      case 'low': return { title: t.qcSugarLow, tone: 'crit', advice: t.qcSugarLowMsg };
      case 'normal': return { title: t.qcSugarNormal, tone: 'ok' };
      case 'above_normal': return { title: t.qcSugarAbove, tone: 'attn', advice: t.qcRecheck };
      default: return { title: t.qcSugarHigh, tone: 'crit', advice: t.qcRecheck };
    }
  }
  const title = { underweight: t.qcBmiUnder, normal: t.qcBmiNormal, overweight: t.qcBmiOver, obese: t.qcBmiObese }[r.category] ?? r.category;
  return { title, tone: r.category === 'normal' ? 'ok' : 'attn', advice: t.qcBmiNote };
}

const TONE: Record<Tone, string> = {
  ok: 'border-ok/25 bg-ok-tint', attn: 'border-attn/25 bg-attn-tint', crit: 'border-crit/30 bg-crit-tint',
};
const ICON: Record<Tone, typeof CheckCircle2> = { ok: CheckCircle2, attn: CircleAlert, crit: AlertTriangle };
const ICON_COLOR: Record<Tone, string> = { ok: 'text-ok', attn: 'text-attn', crit: 'text-crit' };

/** Home: blood pressure, blood sugar and BMI ranges (educational — the cut-offs live in the backend). */
export function QuickChecks({ language }: { language: string }) {
  const t = ui(language);
  const [kind, setKind] = useState<QuickCheckKind>('bp');
  const [values, setValues] = useState<Partial<Record<Field, string>>>({});
  const [timing, setTiming] = useState<'fasting' | 'after_meal'>('fasting');
  const [result, setResult] = useState<QuickCheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const choose = (k: QuickCheckKind) => { setKind(k); setResult(null); setError(null); };
  const change = (f: Field, v: string) => { setValues((p) => ({ ...p, [f]: v })); setResult(null); setError(null); };
  const num = (f: Field) => {
    const v = (values[f] ?? '').trim().replace(',', '.');
    return v === '' || Number.isNaN(Number(v)) ? undefined : Number(v);
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const body = kind === 'bp' ? { systolic: num('systolic'), diastolic: num('diastolic') }
      : kind === 'sugar' ? { value: num('value'), timing } : { height_cm: num('height_cm'), weight_kg: num('weight_kg') };
    api.quickCheck(kind, body)
      .then((r) => { setResult(r); setError(null); })
      .catch((err) => {
        const bad = invalidFields(err);
        if (!bad) { setError(errorText(err, t)); return; }
        if (bad.order) { setError(t.qcInvalidOrder); return; }
        if (bad.together) { setError(t.qcInvalidTogether); return; }
        const [f, range] = Object.entries(bad).find(([k]) => k !== 'timing') ?? [];
        setError(f && range ? fmt(t.qcInvalidRange, { field: label(f, t), min: range[0], max: range[1] }) : t.qcInvalidGeneric);
      })
      .finally(() => setBusy(false));
  };

  const d = result ? describe(result, t) : null;
  const Icon = d ? ICON[d.tone] : null;
  const tabs: { k: QuickCheckKind; name: string }[] = [{ k: 'bp', name: t.qcBp }, { k: 'sugar', name: t.qcSugar }, { k: 'bmi', name: t.qcBmi }];

  return (
    <section className="card space-y-4 p-5" aria-labelledby="home-qc">
      <div>
        <h2 id="home-qc" className="flex items-center gap-2 text-lg font-semibold text-ink"><Activity size={20} className="text-brand" /> {t.qcTitle}</h2>
        <p className="mt-1 text-sm text-muted">{t.qcIntro}</p>
      </div>

      <div className="flex flex-wrap gap-2" role="group" aria-label={t.qcTitle}>
        {tabs.map((x) => (
          <button key={x.k} type="button" onClick={() => choose(x.k)} aria-pressed={kind === x.k}
            className={`rounded-full border px-3.5 py-1.5 text-sm font-semibold transition-colors ${kind === x.k ? 'border-brand bg-brand text-white' : 'border-line bg-white text-ink hover:bg-page'}`}>
            {x.name}
          </button>
        ))}
      </div>

      <form onSubmit={submit} className="space-y-3" noValidate>
        <div className="grid gap-3 sm:grid-cols-2">
          {FIELDS[kind].map((f) => (
            <div key={f.name} className="space-y-1">
              <label htmlFor={`qc-${f.name}`} className="block text-sm font-semibold text-ink">{label(f.name, t)}</label>
              <div className="flex items-center gap-2">
                <input id={`qc-${f.name}`} type="number" inputMode="decimal" step="any" dir="ltr" value={values[f.name] ?? ''}
                  onChange={(e) => change(f.name, e.target.value)} className="input min-w-0 flex-1" />
                <span dir="ltr" className="w-14 flex-shrink-0 text-sm text-muted">{f.unit}</span>
              </div>
            </div>
          ))}
        </div>
        {kind === 'sugar' && (
          <fieldset className="flex flex-wrap gap-x-5 gap-y-2">
            {([['fasting', t.qcFasting], ['after_meal', t.qcAfterMeal]] as const).map(([k, name]) => (
              <label key={k} className="flex cursor-pointer items-center gap-2 text-base text-ink">
                <input type="radio" name="qc-timing" checked={timing === k} onChange={() => { setTiming(k); setResult(null); }} className="h-4 w-4 accent-brand" />
                {name}
              </label>
            ))}
          </fieldset>
        )}
        <button type="submit" disabled={busy} className="btn-primary btn-sm">
          {busy && <Loader2 size={16} className="animate-spin" />} {t.qcCheck}
        </button>
      </form>

      {error && <p role="alert" className="text-sm font-medium text-crit">{error}</p>}

      {d && Icon && result && (
        <div role={d.urgent ? 'alert' : 'status'} className={`space-y-2 rounded-lg border p-4 ${TONE[d.tone]}`}>
          <p className="flex items-center gap-2 text-lg font-semibold text-ink">
            <Icon size={20} className={ICON_COLOR[d.tone]} />
            {result.check === 'bmi' && result.bmi != null ? `${fmt(t.qcBmiValue, { bmi: result.bmi })} · ${d.title}` : d.title}
          </p>
          {d.advice && <p className={`text-base ${d.urgent ? 'font-semibold text-crit' : 'text-ink'}`}>{d.advice}</p>}
          {d.urgent && <EmergencyCallButtons lang={language} size="sm" />}
          <p className="text-sm text-muted">{t.qcNotDiagnosis}</p>
        </div>
      )}
    </section>
  );
}
