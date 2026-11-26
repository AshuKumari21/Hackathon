import { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle, ArrowLeft, ArrowRight, Bone, Brain, Check, CheckCircle2, Droplets, FolderPlus, Hand, HeartPulse, House, Loader2,
  MapPin, MessageCircle, Mic, MicOff, RotateCcw, Siren, Soup, Stethoscope, Thermometer, X,
} from 'lucide-react';
import { api, errorText, firstSpecialist, type CheckupArea, type PredictResult, type UrgencyResult } from '../lib/api';
import { fmt, ui, type Strings } from '../lib/i18n';
import { storage } from '../lib/storage';
import { voiceInputMessage } from '../lib/voiceMessages';
import { ReadAloudButton, VoiceHelp } from './ReadAloud';
import { Disclaimer, EmergencyCallButtons, ErrorNote, SectionTitle } from './ui';
import { useSpeechInput } from './useSpeechInput';

type Step = 1 | 2 | 3 | 'result';
type AreaId = 'head' | 'chest' | 'stomach' | 'skin' | 'urine' | 'joints' | 'body';
type RedFlag = 'breathing' | 'chest_pain' | 'confusion' | 'bleeding' | 'baby_fever';

const AREAS: { id: AreaId; icon: typeof Brain; label: keyof Strings }[] = [
  { id: 'head', icon: Brain, label: 'hcAreaHead' },
  { id: 'chest', icon: HeartPulse, label: 'hcAreaChest' },
  { id: 'stomach', icon: Soup, label: 'hcAreaStomach' },
  { id: 'skin', icon: Hand, label: 'hcAreaSkin' },
  { id: 'urine', icon: Droplets, label: 'hcAreaUrine' },
  { id: 'joints', icon: Bone, label: 'hcAreaJoints' },
  { id: 'body', icon: Thermometer, label: 'hcAreaBody' },
];
const DAYS: { days: number; label: keyof Strings }[] = [
  { days: 1, label: 'hcDays1' }, { days: 3, label: 'hcDays2' }, { days: 5, label: 'hcDays3' }, { days: 8, label: 'hcDays4' },
];
const SEVERITY: { id: string; label: keyof Strings }[] = [
  { id: 'mild', label: 'hcMild' }, { id: 'moderate', label: 'hcModerate' }, { id: 'severe', label: 'hcSevere' },
];
const AGES: { id: string; label: keyof Strings }[] = [
  { id: 'child', label: 'hcAgeChild' }, { id: 'adult', label: 'hcAgeAdult' }, { id: 'older', label: 'hcAgeOlder' },
];
const RED_FLAGS: { id: RedFlag; label: keyof Strings }[] = [
  { id: 'breathing', label: 'hcRedBreathing' }, { id: 'chest_pain', label: 'hcRedChest' },
  { id: 'confusion', label: 'hcRedConfusion' }, { id: 'bleeding', label: 'hcRedBleeding' }, { id: 'baby_fever', label: 'hcRedBabyFever' },
];
const REASON: Record<string, keyof Strings> = {
  safety_rules: 'hcWhySafety', severe: 'hcWhySevere', long_duration: 'hcWhyLong', child: 'hcWhyChild',
  older: 'hcWhyOlder', condition: 'hcWhyCondition',
};
const s = (t: Strings, k: keyof Strings) => t[k] as string;

/** High / Medium / Low instead of percentages. */
function matchLevel(p: number, t: Strings): string {
  return p >= 0.6 ? t.hcMatchHigh : p >= 0.3 ? t.hcMatchMedium : t.hcMatchLow;
}

/** The result on screen as plain text, for read-aloud. */
function resultSpeech(r: PredictResult, u: UrgencyResult | null, t: Strings): string {
  const urgency = !u ? [] : u.level === 'emergency' ? [t.hcUrgEmergency, u.message]
    : u.level === 'doctor' ? [t.hcUrgDoctor, t.hcUrgDoctorBody] : [t.hcUrgHome, t.hcUrgHomeBody];
  if (r.needs_more_info) {
    const care = (r.symptom_care ?? []).map((c) => [fmt(t.pcCareFor, { name: c.name }), ...c.care, c.medicines, c.caution,
      `${t.pcSeeDoctorIf} ${c.see_doctor_if}`].join('. '));
    return [...urgency, t.pcMoreTitle, ...care].join('. ');
  }
  const top = r.predictions[0];
  return [...urgency, t.pcClosest, top.display_name ?? top.name, matchLevel(top.probability, t),
    `${t.specialist}: ${top.specialist_display ?? top.specialist}`, r.top_info.description, t.whatYouCanDo,
    ...r.top_info.self_care, t.urgentIf, ...r.top_info.urgent_signs].filter(Boolean).join('. ');
}

function Choice({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" onClick={onClick} aria-pressed={active}
      className={`min-h-[48px] rounded-xl border px-3 py-2 text-[15px] font-medium transition-colors ${active
        ? 'border-brand bg-brand text-white' : 'border-line bg-white text-ink hover:border-brand'}`}>
      {children}
    </button>
  );
}

/**
 * Guided health check-up: where is the problem → pick symptoms → a few quick questions → result.
 * The urgency level comes from simple conservative rules on the server (/api/checkup/urgency), not from the ML model.
 */
export function HealthCheckup({ language, onAskAssistant, onFindDoctor }: {
  language: string; onAskAssistant?: (text: string) => void; onFindDoctor?: (specialist: string) => void;
}) {
  const t = ui(language);
  const [step, setStep] = useState<Step>(1);
  const [catalog, setCatalog] = useState<CheckupArea[]>([]);
  const [area, setArea] = useState<AreaId | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [text, setText] = useState('');
  const [showOther, setShowOther] = useState(false);
  const [days, setDays] = useState<number | null>(null);
  const [severity, setSeverity] = useState<string | null>(null);
  const [age, setAge] = useState<string | null>(null);
  const [red, setRed] = useState<Partial<Record<RedFlag, boolean>>>({});
  const [hint, setHint] = useState<string | null>(null);
  const [predict, setPredict] = useState<PredictResult | null>(null);
  const [urgency, setUrgency] = useState<UrgencyResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const topRef = useRef<HTMLDivElement>(null);
  const speech = useSpeechInput(language, (heard) => setText((p) => (p ? `${p} ${heard}` : heard)));
  const voiceMsg = voiceInputMessage(speech, t);

  // symptom lists in the chosen language
  useEffect(() => {
    let alive = true;
    api.checkupSymptoms(language).then((r) => { if (alive) setCatalog(r.areas); }).catch(() => { /* shown when needed */ });
    return () => { alive = false; };
  }, [language]);

  const labels = useMemo(() => {
    const m = new Map<string, string>();
    catalog.forEach((a) => a.symptoms.forEach((x) => m.set(x.key, x.label)));
    return m;
  }, [catalog]);
  const areaSymptoms = catalog.find((a) => a.area === area)?.symptoms ?? [];
  const total = 3;
  const goto = (next: Step) => { setHint(null); setStep(next); topRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
  const toggle = (key: string) => setSelected((p) => (p.includes(key) ? p.filter((k) => k !== key) : [...p, key]));
  const answeredAll = days !== null && severity !== null && age !== null && RED_FLAGS.every((f) => red[f.id] !== undefined);

  async function assess() {
    if (!answeredAll) { setHint(t.hcAnswerAll); return; }
    goto('result');
    setLoading(true);
    setError(null);
    setSaved(false);
    const describe = [...selected, text.trim()].filter(Boolean).join(', ');
    const flags = Object.fromEntries(RED_FLAGS.map((f) => [f.id, !!red[f.id]]));
    try {
      const p = await api.predict(describe, language);
      const sure = !p.needs_more_info && p.is_confident;
      const u = await api.urgency({ symptoms: selected, text, days, severity, age_group: age, red_flags: flags,
        condition: sure ? p.predictions[0]?.id ?? null : null, language });
      setPredict(p);
      setUrgency(u);
    } catch (e) {
      setError(errorText(e, t));
    } finally {
      setLoading(false);
    }
  }

  // the result follows the language: ask again when it changes (latest-ref pattern, no state set in the effect)
  const assessRef = useRef(assess);
  useEffect(() => { assessRef.current = assess; });
  const shownLang = useRef(language);
  useEffect(() => {
    if (shownLang.current === language) return;
    shownLang.current = language;
    if (step === 'result' && !loading) void assessRef.current();
  }, [language, step, loading]);

  function restart() {
    setStep(1); setArea(null); setSelected([]); setText(''); setShowOther(false); setDays(null); setSeverity(null);
    setAge(null); setRed({}); setPredict(null); setUrgency(null); setError(null); setHint(null); setSaved(false);
  }

  const answerLabel = (list: { label: keyof Strings }[], match: (i: number) => boolean) => {
    const i = list.findIndex((_, idx) => match(idx));
    return i >= 0 ? s(t, list[i].label) : '';
  };
  const summary = fmt(t.hcAskSummary, {
    symptoms: [...selected.map((k) => labels.get(k) ?? k), text.trim()].filter(Boolean).join(', '),
    days: answerLabel(DAYS, (i) => DAYS[i].days === days),
    severity: answerLabel(SEVERITY, (i) => SEVERITY[i].id === severity),
    age: answerLabel(AGES, (i) => AGES[i].id === age),
  });

  const stepNo = step === 'result' ? total : step;
  const back = () => goto(step === 'result' ? 3 : step === 3 ? 2 : 1);

  return (
    <div className="space-y-6" ref={topRef}>
      <SectionTitle icon={<Stethoscope />} title={t.predictor} desc={t.pcDesc} />

      <section className="card mx-auto max-w-3xl space-y-6 p-4 sm:p-6">
        {/* Progress + back */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          {step !== 1 ? (
            <button onClick={back} className="btn-ghost min-h-[44px] px-3"><ArrowLeft size={18} className="rtl:rotate-180" /> {t.hcBack}</button>
          ) : <span />}
          {step !== 'result' && (
            <div className="flex min-w-[10rem] flex-1 flex-col items-end gap-1 sm:flex-none">
              <span className="text-sm font-medium text-muted">{fmt(t.hcStep, { n: stepNo, total })}</span>
              <div className="h-2 w-full max-w-[12rem] overflow-hidden rounded-full bg-page" aria-hidden>
                <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${(Number(stepNo) / total) * 100}%` }} />
              </div>
            </div>
          )}
        </div>

        {/* Step 1 — where is the problem? */}
        {step === 1 && (
          <div className="space-y-4">
            <div>
              <h2 className="text-xl font-bold text-ink">{t.hcWhereTitle}</h2>
              <p className="mt-1 text-base text-muted">{t.hcWhereHint}</p>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {AREAS.map((a) => (
                <button key={a.id} onClick={() => { setArea(a.id); goto(2); }}
                  className={`flex min-h-[112px] flex-col items-center justify-center gap-2 rounded-2xl border-2 p-3 text-center transition-colors ${area === a.id
                    ? 'border-brand bg-brand-tint' : 'border-line bg-white hover:border-brand'} ${a.id === 'body' ? 'col-span-2 sm:col-span-1' : ''}`}>
                  <span className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-tint text-brand"><a.icon size={26} /></span>
                  <span className="text-[15px] font-semibold leading-snug text-ink">{s(t, a.label)}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Step 2 — pick symptoms */}
        {step === 2 && area && (
          <div className="space-y-5">
            <div>
              <h2 className="text-xl font-bold text-ink">{t.hcPickTitle}</h2>
              <p className="mt-1 text-base text-muted">
                {s(t, AREAS.find((a) => a.id === area)!.label)} · {t.hcPickHint}
              </p>
            </div>

            {selected.length > 0 && (
              <div>
                <div className="label mb-2">{fmt(t.hcSelected, { n: selected.length })}</div>
                <div className="flex flex-wrap gap-2">
                  {selected.map((k) => (
                    <button key={k} onClick={() => toggle(k)} className="chip-brand min-h-[36px] gap-1" aria-label={`${labels.get(k) ?? k} ×`}>
                      <span dir="auto">{labels.get(k) ?? k}</span> <X size={14} aria-hidden />
                    </button>
                  ))}
                </div>
              </div>
            )}

            <ul className="grid gap-2 sm:grid-cols-2">
              {areaSymptoms.map((x) => {
                const on = selected.includes(x.key);
                return (
                  <li key={x.key}>
                    <label className={`flex min-h-[52px] cursor-pointer items-center gap-3 rounded-xl border px-3 py-2 ${on ? 'border-brand bg-brand-tint' : 'border-line bg-white hover:border-brand'}`}>
                      <input type="checkbox" checked={on} onChange={() => toggle(x.key)} className="h-5 w-5 flex-shrink-0 accent-brand" />
                      <span dir="auto" className="text-[15px] text-ink regional-text">{x.label}</span>
                    </label>
                  </li>
                );
              })}
            </ul>

            <div>
              <button onClick={() => setShowOther((v) => !v)} className="btn-ghost min-h-[44px] px-2 text-brand" aria-expanded={showOther}>
                + {t.hcOtherArea}
              </button>
              {showOther && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {AREAS.filter((a) => a.id !== area).map((a) => (
                    <button key={a.id} onClick={() => { setArea(a.id); setShowOther(false); }}
                      className="flex min-h-[44px] items-center gap-2 rounded-full border border-line bg-white px-3 text-[15px] text-ink hover:border-brand">
                      <a.icon size={18} className="text-brand" /> {s(t, a.label)}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <label htmlFor="hc-text" className="block text-base font-semibold text-ink">{t.hcOwnWords}</label>
              <div className="relative">
                <textarea id="hc-text" dir="auto" rows={2} value={text} onChange={(e) => setText(e.target.value)}
                  placeholder={t.hcOwnWordsPlaceholder} className="input resize-none pe-14 regional-text" />
                {speech.supported && (
                  <button onClick={speech.toggle} disabled={speech.transcribing} aria-pressed={speech.listening}
                    aria-label={speech.listening ? t.pcSpeakStop : t.pcSpeak}
                    className={`absolute end-2 top-2 rounded-lg p-2 ${speech.listening ? 'bg-crit-tint text-crit' : 'text-muted hover:bg-page hover:text-ink'}`}>
                    {speech.listening ? <MicOff className="animate-pulseDot" /> : <Mic />}
                  </button>
                )}
              </div>
              {speech.listening && <p role="status" className="text-sm font-medium text-crit">{speech.method === 'online' ? t.voiceRecording : t.listening}</p>}
              {voiceMsg && !speech.listening && (
                <div role="status" className="flex flex-wrap items-center gap-2 text-sm text-muted">
                  {speech.transcribing && <Loader2 size={16} className="animate-spin text-brand" />}
                  <span>{voiceMsg}</span>
                  {speech.canRetry && <button onClick={speech.retry} className="btn-outline px-2 py-0.5 text-xs">{t.retry}</button>}
                  {(speech.error === 'unavailable' || speech.error === 'unsupported' || speech.error === 'offline') && <VoiceHelp lang={language} />}
                </div>
              )}
            </div>

            {hint && <p role="alert" className="text-sm font-medium text-crit">{hint}</p>}
            <button onClick={() => (selected.length || text.trim().length >= 3 ? goto(3) : setHint(t.hcPickNeeded))}
              className="btn-primary min-h-[48px] w-full text-base">
              {t.hcNext} <ArrowRight size={18} className="rtl:rotate-180" />
            </button>
          </div>
        )}

        {/* Step 3 — quick questions */}
        {step === 3 && (
          <div className="space-y-6">
            <h2 className="text-xl font-bold text-ink">{t.hcQuestionsTitle}</h2>
            <fieldset className="space-y-2">
              <legend className="mb-2 text-base font-semibold text-ink">{t.hcDaysQ}</legend>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                {DAYS.map((d) => <Choice key={d.days} active={days === d.days} onClick={() => setDays(d.days)}>{s(t, d.label)}</Choice>)}
              </div>
            </fieldset>
            <fieldset className="space-y-2">
              <legend className="mb-2 text-base font-semibold text-ink">{t.hcSeverityQ}</legend>
              <div className="grid grid-cols-3 gap-2">
                {SEVERITY.map((x) => <Choice key={x.id} active={severity === x.id} onClick={() => setSeverity(x.id)}>{s(t, x.label)}</Choice>)}
              </div>
            </fieldset>
            <fieldset className="space-y-2">
              <legend className="mb-2 text-base font-semibold text-ink">{t.hcAgeQ}</legend>
              <div className="grid grid-cols-3 gap-2">
                {AGES.map((x) => <Choice key={x.id} active={age === x.id} onClick={() => setAge(x.id)}>{s(t, x.label)}</Choice>)}
              </div>
            </fieldset>
            <fieldset className="space-y-2 rounded-xl border border-crit/25 bg-crit-tint/40 p-3 sm:p-4">
              <legend className="flex items-center gap-2 px-1 text-base font-semibold text-crit"><AlertTriangle size={18} /> {t.hcRedTitle}</legend>
              <ul className="space-y-2">
                {RED_FLAGS.map((f) => (
                  <li key={f.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-3 py-2">
                    <span className="text-[15px] text-ink">{s(t, f.label)}</span>
                    <span className="flex gap-2">
                      <Choice active={red[f.id] === true} onClick={() => setRed((r) => ({ ...r, [f.id]: true }))}>{t.hcYes}</Choice>
                      <Choice active={red[f.id] === false} onClick={() => setRed((r) => ({ ...r, [f.id]: false }))}>{t.hcNo}</Choice>
                    </span>
                  </li>
                ))}
              </ul>
            </fieldset>
            {hint && <p role="alert" className="text-sm font-medium text-crit">{hint}</p>}
            <button onClick={() => void assess()} className="btn-primary min-h-[48px] w-full text-base">
              {t.hcSeeResult} <ArrowRight size={18} className="rtl:rotate-180" />
            </button>
          </div>
        )}

        {/* Result */}
        {step === 'result' && (
          <div className="space-y-5">
            {loading && <div className="flex items-center gap-2 text-base text-muted"><Loader2 className="animate-spin" /> {t.haPreparing}</div>}
            {error && <ErrorNote message={error} onRetry={() => void assess()} retryLabel={t.retry} />}
            {urgency && <UrgencyBanner u={urgency} t={t} language={language} />}
            {predict && !loading && <ResultBody r={predict} t={t} language={language} urgency={urgency} onFindDoctor={onFindDoctor} />}
            {predict && !loading && (
              <div className="grid gap-3 sm:grid-cols-2">
                <button disabled={saved} className="btn-secondary min-h-[48px]" onClick={() => {
                  const sure = !predict.needs_more_info && predict.is_confident;
                  void storage.records.add('checkup', { symptoms: selected, text, days, severity, age_group: age,
                    red_flags: Object.fromEntries(RED_FLAGS.map((f) => [f.id, !!red[f.id]])),
                    condition: sure ? predict.predictions[0]?.id ?? null : null, urgency: urgency?.level }).then(() => setSaved(true));
                }}>
                  {saved ? <><Check size={18} /> {t.recSaved}</> : <><FolderPlus size={18} /> {t.recSave}</>}
                </button>
                {onFindDoctor && predict.needs_more_info && urgency?.level === 'doctor' && (
                  <button onClick={() => onFindDoctor('General Physician')} className="btn-secondary min-h-[48px]"><MapPin size={18} /> {t.findDoctor}</button>
                )}
                {onAskAssistant && (
                  <button onClick={() => onAskAssistant(summary)} className="btn-secondary min-h-[48px]">
                    <MessageCircle /> {t.pcAskAssistant}
                  </button>
                )}
                <button onClick={restart} className="btn-ghost min-h-[48px] border border-line"><RotateCcw size={18} /> {t.hcStartAgain}</button>
              </div>
            )}
            <Disclaimer lang={language} />
          </div>
        )}
      </section>
    </div>
  );
}

export function UrgencyBanner({ u, t, language }: { u: UrgencyResult; t: Strings; language: string }) {
  const why = u.reasons.map((r) => (r.startsWith('red_flag:') ? t.hcWhyRedFlag : REASON[r] ? s(t, REASON[r]) : '')).filter(Boolean);
  const uniqueWhy = Array.from(new Set(why));
  if (u.level === 'emergency') {
    return (
      <div role="alert" className="space-y-3 rounded-2xl border-2 border-crit bg-crit-tint p-4 sm:p-5">
        <h2 className="flex items-center gap-2 text-xl font-bold text-crit"><Siren /> {t.hcUrgEmergency}</h2>
        <p dir="auto" className="text-base text-ink regional-text">{u.message}</p>
        <EmergencyCallButtons lang={language} />
        {uniqueWhy.length > 0 && <p className="text-sm text-ink"><span className="font-semibold">{t.hcWhy}</span> {uniqueWhy.join('; ')}</p>}
      </div>
    );
  }
  const doctor = u.level === 'doctor';
  return (
    <div role="status" className={`space-y-2 rounded-2xl border-2 p-4 sm:p-5 ${doctor ? 'border-attn bg-attn-tint' : 'border-ok bg-ok-tint'}`}>
      <h2 className={`flex items-center gap-2 text-xl font-bold ${doctor ? 'text-attn' : 'text-ok'}`}>
        {doctor ? <Stethoscope /> : <House />} {doctor ? t.hcUrgDoctor : t.hcUrgHome}
      </h2>
      <p className="text-base text-ink">{doctor ? t.hcUrgDoctorBody : t.hcUrgHomeBody}</p>
      {!doctor && u.advice === 'ors_and_warning_signs' && <p className="rounded-lg bg-white/70 p-3 text-base font-medium text-ink">{t.hcGastroAdvice}</p>}
      {uniqueWhy.length > 0 && <p className="text-sm text-ink"><span className="font-semibold">{t.hcWhy}</span> {uniqueWhy.join('; ')}</p>}
    </div>
  );
}

export function ResultBody({ r, t, language, urgency, onFindDoctor }: {
  r: PredictResult; t: Strings; language: string; urgency: UrgencyResult | null; onFindDoctor?: (specialist: string) => void;
}) {
  const top = r.predictions[0];
  const spoken = resultSpeech(r, urgency, t);
  return (
    <div className="space-y-5">
      <div className="flex justify-end">
        <ReadAloudButton key={`${language}:${spoken.length}:${spoken.slice(0, 40)}`} text={spoken} lang={language} uiLang={language} className="btn-secondary btn-sm" />
      </div>
      {r.needs_more_info ? (
        // only common symptoms: care advice, no disease name
        <div className="space-y-4">
          <p className="rounded-xl border border-attn/25 bg-attn-tint p-4 text-[15px] text-ink">
            <span className="block font-semibold">{t.pcMoreTitle}</span>
            {r.matched_symptoms.length >= 2 ? t.pcMoreCommon : t.pcMoreFew}
          </p>
          {r.symptom_care?.map((c) => (
            <div key={c.key} className="space-y-3 rounded-xl border border-line p-4">
              <h3 className="text-base font-semibold text-ink">{fmt(t.pcCareFor, { name: c.name })}</h3>
              <ul className="space-y-1.5 text-[15px] text-ink regional-text">
                {c.care.map((x) => <li key={x} className="flex gap-2"><CheckCircle2 size={18} className="mt-0.5 flex-shrink-0 text-ok" />{x}</li>)}
              </ul>
              <p className="text-[15px] text-ink regional-text">{c.medicines}</p>
              <p className="text-sm text-muted regional-text">{c.caution}</p>
              <p className="rounded-lg border border-crit/20 bg-crit-tint p-3 text-sm text-ink regional-text">
                <span className="font-semibold text-crit">{t.pcSeeDoctorIf} </span>{c.see_doctor_if}
              </p>
            </div>
          ))}
        </div>
      ) : top && (
        <>
          <div className="space-y-2">
            <div className="text-sm font-semibold text-muted">{t.pcClosest}</div>
            <h3 className="flex flex-wrap items-center gap-2 text-2xl font-bold text-ink">
              {top.display_name ?? top.name}
              <span className="chip-brand text-sm"><Check size={14} /> {matchLevel(top.probability, t)}</span>
            </h3>
            <p className="flex flex-wrap items-center gap-2 text-base text-muted"><Stethoscope size={18} className="text-brand" /> {t.specialist}: <span className="font-medium text-ink">{top.specialist_display ?? top.specialist}</span>
              {onFindDoctor && <button onClick={() => onFindDoctor(firstSpecialist(top.specialist))} className="btn-outline min-h-[40px] px-3 text-sm"><MapPin size={16} /> {t.findDoctor}</button>}
            </p>
            {r.top_info.description && <p className="text-base text-ink regional-text">{r.top_info.description}</p>}
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl bg-page p-4">
              <h4 className="mb-2 text-base font-semibold text-ink">{t.whatYouCanDo}</h4>
              <ul className="space-y-1.5 text-[15px] text-ink regional-text">
                {r.top_info.self_care.map((x) => <li key={x} className="flex gap-2"><CheckCircle2 size={18} className="mt-0.5 flex-shrink-0 text-ok" />{x}</li>)}
              </ul>
            </div>
            <div className="rounded-xl border border-crit/20 bg-crit-tint p-4">
              <h4 className="mb-2 text-base font-semibold text-crit">{t.urgentIf}</h4>
              <ul className="space-y-1.5 text-[15px] text-ink regional-text">
                {r.top_info.urgent_signs.map((x) => <li key={x} className="flex gap-2"><AlertTriangle size={18} className="mt-0.5 flex-shrink-0 text-crit" />{x}</li>)}
              </ul>
            </div>
          </div>
          {r.predictions.length > 1 && (
            <div>
              <h4 className="mb-2 text-base font-semibold text-ink">{t.pcOthers}</h4>
              <ul className="divide-y divide-line rounded-xl border border-line">
                {r.predictions.slice(1, 4).map((p) => (
                  <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-[15px]">
                    <span className="font-medium text-ink">{p.display_name ?? p.name}</span>
                    <span className="flex flex-wrap items-center gap-2 text-sm text-muted">
                      <span>{p.specialist_display ?? p.specialist}</span>
                      <span className="chip-muted">{matchLevel(p.probability, t)}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}
