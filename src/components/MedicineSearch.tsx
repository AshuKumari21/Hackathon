import { useEffect, useRef, useState } from 'react';
import { Loader2, Pill, Search, ShieldAlert, X } from 'lucide-react';
import { api, errorText, type MedicineResult } from '../lib/api';
import { useDebounced } from '../lib/useBackend';
import { fmt, ui, type Strings } from '../lib/i18n';
import { ReadAloudButton } from './ReadAloud';
import { ErrorNote, SectionTitle } from './ui';

/** Names people often look up (they are searched as typed — brand or generic). */
const POPULAR = ['Dolo 650', 'Pantoprazole', 'Glycomet', 'Azithromycin', 'Cetirizine', 'Combiflam', 'Amlodipine', 'Montair LC'];

function MedicineCard({ m, t, language }: { m: MedicineResult; t: Strings; language: string }) {
  const spoken = [m.generic, `${t.msUse}: ${m.use}`, `${t.msCaution}: ${m.caution}`, t.msSafety].join('. ');
  return (
    <li className="card space-y-3 p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 space-y-1">
          <div className="text-sm font-medium text-muted">{t.msGeneric}</div>
          <h3 className="flex items-center gap-2 text-xl font-bold text-ink"><Pill size={20} className="flex-shrink-0 text-brand" /> {m.generic}</h3>
        </div>
        <ReadAloudButton key={`${language}:${m.generic}`} text={spoken} lang={language} uiLang={language} className="btn-secondary btn-sm" />
      </div>
      {m.brands.length > 0 && (
        <div>
          <div className="label mb-1.5">{t.msBrands}</div>
          <div className="flex flex-wrap gap-1.5">{m.brands.map((b) => <span key={b} className="chip-muted">{b}</span>)}</div>
        </div>
      )}
      <div>
        <div className="label mb-1">{t.msUse}</div>
        <p dir="auto" className="text-base text-ink regional-text">{m.use}</p>
      </div>
      <div>
        <div className="label mb-1">{t.msCaution}</div>
        <p dir="auto" className="text-base text-ink regional-text">{m.caution}</p>
      </div>
      <p className="flex items-start gap-2 rounded-lg border border-attn/25 bg-attn-tint p-3 text-[15px] font-medium text-ink">
        <ShieldAlert size={18} className="mt-0.5 flex-shrink-0 text-attn" /> {t.msSafety}
      </p>
    </li>
  );
}

/** Look up a medicine by brand or generic name (spelling mistakes allowed). Never shows a dose. */
export function MedicineSearch({ language }: { language: string }) {
  const t = ui(language);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<MedicineResult[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0); // "Try again" after an error
  const debounced = useDebounced(query.trim(), 250);
  const reqId = useRef(0);

  // instant results while typing; asked again when the language changes (use / caution are translated)
  useEffect(() => {
    const id = ++reqId.current;
    if (debounced.length < 2) return;
    api.searchMedicines(debounced, language)
      .then((r) => { if (id === reqId.current) { setResults(r.results); setError(null); } })
      .catch((e) => { if (id === reqId.current) setError(errorText(e, t)); })
      .finally(() => { if (id === reqId.current) setSearching(false); });
  }, [debounced, language, attempt]); // eslint-disable-line react-hooks/exhaustive-deps

  const onType = (v: string) => {
    setQuery(v);
    setSearching(v.trim().length >= 2);
    if (v.trim().length < 2) { setResults(null); setError(null); }
  };
  const showEmpty = query.trim().length < 2;

  return (
    <div className="space-y-6">
      <SectionTitle icon={<Pill />} title={t.medicines} desc={t.msDesc} />

      <section className="card mx-auto max-w-3xl space-y-4 p-4 sm:p-6">
        <label htmlFor="med-search" className="block text-base font-semibold text-ink">{t.msSearchLabel}</label>
        <div className="relative">
          <Search size={20} className="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-muted" />
          <input id="med-search" type="search" dir="auto" autoComplete="off" value={query} onChange={(e) => onType(e.target.value)}
            placeholder={t.msPlaceholder} className="input min-h-[52px] ps-11 pe-11 text-base" />
          {query && (
            <button onClick={() => onType('')} className="absolute end-2 top-1/2 -translate-y-1/2 rounded-lg p-2 text-muted hover:text-ink" aria-label={t.dismiss}>
              <X size={18} />
            </button>
          )}
        </div>
        <div role="status" aria-live="polite" className="min-h-[1.5rem] text-sm text-muted">
          {searching ? <span className="flex items-center gap-2"><Loader2 size={16} className="animate-spin" /> {t.msSearching}</span>
            : !showEmpty && results && results.length > 0 ? fmt(t.msResults, { n: results.length }) : null}
        </div>

        {showEmpty && (
          <div>
            <div className="label mb-2">{t.msPopular}</div>
            <div className="flex flex-wrap gap-2">
              {POPULAR.map((p) => (
                <button key={p} onClick={() => onType(p)} className="min-h-[44px] rounded-full border border-line bg-white px-4 text-[15px] text-ink hover:border-brand hover:text-brand">{p}</button>
              ))}
            </div>
          </div>
        )}
        {error && <ErrorNote message={error} onRetry={() => { setSearching(true); setError(null); setAttempt((a) => a + 1); }} retryLabel={t.retry} />}
        {!showEmpty && !searching && !error && results && results.length === 0 && (
          <p className="rounded-xl border border-line bg-page p-4 text-base text-ink">{t.msNoMatch}</p>
        )}
      </section>

      {!showEmpty && results && results.length > 0 && (
        <ul className="mx-auto max-w-3xl space-y-4">
          {results.map((m) => <MedicineCard key={m.generic} m={m} t={t} language={language} />)}
        </ul>
      )}
    </div>
  );
}
