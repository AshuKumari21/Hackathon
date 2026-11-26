import { useEffect, useMemo, useState } from 'react';
import { CheckCircle2, Info, Loader2, Salad, Sparkles } from 'lucide-react';
import { api, errorText, type DietGuide } from '../lib/api';
import { ui } from '../lib/i18n';
import { storage, type SavedRecord } from '../lib/storage';
import { ReadAloudButton } from './ReadAloud';
import { ErrorNote, SectionTitle } from './ui';

/** Lab tests that point to a condition when they are outside the range (and in which direction). */
const TEST_HINTS: { tests: string[]; dir: 'high' | 'low'; condition: string }[] = [
  { tests: ['HbA1c', 'Fasting Blood Sugar', 'Post-Prandial Blood Sugar', 'Random Blood Sugar'], dir: 'high', condition: 'diabetes' },
  { tests: ['Hemoglobin', 'Serum Iron', 'Ferritin'], dir: 'low', condition: 'anemia' },
  { tests: ['LDL Cholesterol', 'Total Cholesterol', 'Triglycerides'], dir: 'high', condition: 'heart_disease' },
  { tests: ['Serum Creatinine', 'Blood Urea'], dir: 'high', condition: 'kidney_disease' },
];
/** Words in a prescribed medicine's "commonly used for" text that point to a condition. */
const USE_HINTS: { words: RegExp; condition: string }[] = [
  { words: /diabetes/i, condition: 'diabetes' },
  { words: /blood pressure|hypertension/i, condition: 'hypertension' },
  { words: /acidity|reflux|gerd|ulcer/i, condition: 'gerd' },
  { words: /cholesterol/i, condition: 'heart_disease' },
  { words: /anaemia|anemia|iron deficiency/i, condition: 'anemia' },
];

/** Conditions suggested by the user's latest saved record (only ones that have a diet guide). */
function suggestionsFrom(rec: SavedRecord | undefined, available: Set<string>): string[] {
  if (!rec) return [];
  const out: string[] = [];
  const add = (c: string | null | undefined) => { if (c && available.has(c) && !out.includes(c)) out.push(c); };
  if (rec.type === 'checkup') add(rec.data.condition);
  for (const tst of rec.data.tests ?? []) {
    if (tst.status === 'NORMAL') continue;
    for (const h of TEST_HINTS) if (h.tests.includes(tst.name) && (tst.direction ?? h.dir) === h.dir) add(h.condition);
  }
  for (const m of rec.data.medicines ?? []) {
    for (const h of USE_HINTS) if (h.words.test(m.commonUse ?? '')) add(h.condition);
  }
  return out;
}

export function DiseaseGuidance({ language }: { language: string }) {
  const t = ui(language);
  const [conditions, setConditions] = useState<{ id: string; name: string }[]>([]);
  const [latest, setLatest] = useState<SavedRecord | undefined>(undefined);
  const [picked, setPicked] = useState<string | null>(null);
  const [guide, setGuide] = useState<DietGuide | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    api.dietConditions(language).then((r) => { if (alive) setConditions(r.conditions); }).catch((e) => { if (alive) setError(errorText(e, t)); });
    return () => { alive = false; };
  }, [language]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    let alive = true;
    storage.records.list().then((r) => { if (alive) setLatest(r[0]); });
    return () => { alive = false; };
  }, []);

  const suggested = useMemo(() => suggestionsFrom(latest, new Set(conditions.map((c) => c.id))), [latest, conditions]);
  const current = picked ?? suggested[0] ?? null;

  useEffect(() => {
    if (!current) return;
    let alive = true;
    api.dietGuide(current, language)
      .then((g) => { if (alive) { setGuide(g); setError(null); } })
      .catch((e) => { if (alive) setError(errorText(e, t)); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [current, language]); // eslint-disable-line react-hooks/exhaustive-deps

  const choose = (id: string) => { setPicked(id); setLoading(true); };
  const nameOf = (id: string) => conditions.find((c) => c.id === id)?.name ?? id;
  const shown = guide && guide.id === current ? guide : null;

  return (
    <div className="space-y-6">
      <SectionTitle icon={<Salad />} title={t.diet} desc={t.dtDesc} />

      <section className="card mx-auto max-w-3xl space-y-5 p-4 sm:p-6">
        {suggested.length > 0 && (
          <div>
            <div className="label mb-2 flex items-center gap-1.5"><Sparkles size={14} className="text-brand" /> {t.dtSuggested}</div>
            <div className="flex flex-wrap gap-2">
              {suggested.map((id) => (
                <button key={id} onClick={() => choose(id)} aria-pressed={current === id}
                  className={`min-h-[44px] rounded-full border px-4 text-[15px] font-medium ${current === id ? 'border-brand bg-brand text-white' : 'border-brand/40 bg-brand-tint text-brand'}`}>
                  {nameOf(id)}
                </button>
              ))}
            </div>
          </div>
        )}
        <div>
          <label htmlFor="diet-condition" className="label mb-2 block">{suggested.length ? t.dtAll : t.dtChoose}</label>
          <select id="diet-condition" value={current ?? ''} onChange={(e) => e.target.value && choose(e.target.value)}
            className="input min-h-[48px] cursor-pointer text-base">
            <option value="" disabled>{t.dtChoose}</option>
            {conditions.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
        {error && <ErrorNote message={error} />}
        {!current && !error && <p className="text-base text-muted">{t.dtEmpty}</p>}
        {current && loading && !shown && <p className="flex items-center gap-2 text-muted"><Loader2 className="animate-spin" size={18} /> {t.haPreparing}</p>}
        {shown && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-xl font-bold text-ink">{shown.name} — {t.dtTips}</h2>
              <ReadAloudButton key={`${language}:${shown.id}`} text={[shown.name, ...shown.tips].join('. ')} lang={language} uiLang={language}
                className="btn-secondary btn-sm" />
            </div>
            <ul className="space-y-2">
              {shown.tips.map((tip) => (
                <li key={tip} className="flex gap-2 rounded-lg bg-page p-3 text-[15px] text-ink regional-text">
                  <CheckCircle2 size={18} className="mt-0.5 flex-shrink-0 text-ok" /> <span dir="auto">{tip}</span>
                </li>
              ))}
            </ul>
            <p className="flex items-start gap-2 text-sm text-muted"><Info size={16} className="mt-0.5 flex-shrink-0 text-brand" /> {t.dtNote}</p>
          </div>
        )}
      </section>
    </div>
  );
}
