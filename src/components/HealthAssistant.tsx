import { useEffect, useRef, useState } from 'react';
import { Send, Mic, MicOff, Paperclip, RotateCcw, Loader2, MessageCircle, Languages, Info, X, MapPin } from 'lucide-react';
import { api, errorText, fileToBase64, firstSpecialist, type AiMode, type ChatResponse, type DocumentResult } from '../lib/api';
import { ui, type Strings } from '../lib/i18n';
import { stopSpeaking } from '../lib/voice';
import { ReadAloudButton, VoiceHelp } from './ReadAloud';
import { voiceInputMessage } from '../lib/voiceMessages';
import { EmergencyCallButtons, ErrorNote, RichText } from './ui';
import { useSpeechInput } from './useSpeechInput';

interface Msg {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  time: string;
  meta?: ChatResponse;
  error?: boolean;
  /** The user's message, kept so a "Try again" button can resend it (online helper busy, network error). */
  retryText?: string;
}

/** Languages the assistant can reply in (all 14 app languages + Hinglish). Offline answers exist in each of them;
 *  fuller answers to free questions need the internet. */
const CHAT_LANGUAGES: { code: string; label: string }[] = [
  { code: 'auto', label: '' }, // label comes from i18n
  { code: 'en', label: 'English' },
  { code: 'hinglish', label: 'Hinglish' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'bn', label: 'বাংলা' },
  { code: 'ta', label: 'தமிழ்' },
  { code: 'te', label: 'తెలుగు' },
  { code: 'mr', label: 'मराठी' },
  { code: 'gu', label: 'ગુજરાતી' },
  { code: 'kn', label: 'ಕನ್ನಡ' },
  { code: 'ml', label: 'മലയാളം' },
  { code: 'pa', label: 'ਪੰਜਾਬੀ' },
  { code: 'or', label: 'ଓଡ଼ିଆ' },
  { code: 'as', label: 'অসমীয়া' },
  { code: 'ur', label: 'اردو' },
  { code: 'bho', label: 'भोजपुरी' },
];
const CHAT_LANG_KEY = 'swasthya_chat_language';

/** The app language is the default chat language. */
function defaultChatLang(appLang: string): string {
  return CHAT_LANGUAGES.some((l) => l.code === appLang) ? appLang : 'auto';
}

/** A chat language the user picked here is remembered — but only while the app language stays the same. */
interface ChatChoice { app: string; chat: string }
function readChatChoice(): ChatChoice | null {
  try {
    const v = JSON.parse(localStorage.getItem(CHAT_LANG_KEY) || 'null') as ChatChoice | null;
    if (v && typeof v.app === 'string' && CHAT_LANGUAGES.some((l) => l.code === v.chat)) return v;
  } catch { /* storage unavailable or old format */ }
  return null;
}

/** Language for voice input and read-aloud: the chat language, or the app language with Auto-detect. */
function voiceLang(chatLang: string, appLang: string): string {
  return chatLang === 'auto' ? appLang : chatLang;
}

const now = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
const newId = () => `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;

function summariseDocument(d: DocumentResult, t: Strings): string {
  const lines: string[] = [`**${d.document_type_label}**`];
  if (d.medicines.length) {
    lines.push('', `**${t.haMedsFound}**`);
    d.medicines.forEach((m, i) => lines.push(`• ${i + 1}. ${m.brandName}${m.genericName && m.genericName !== m.brandName ? ` (${m.genericName})` : ''} ${m.dosage} — ${[m.frequency, m.timing, m.duration].filter(Boolean).join(', ') || t.haSeePrescription}`));
  }
  if (d.test_results.length) {
    const label = (s: string) => (s === 'NORMAL' ? t.statusNormal : s === 'CRITICAL' ? t.statusFar : t.statusOutside);
    lines.push('', `**${t.haTestResults}**`);
    d.test_results.forEach((x) => lines.push(`• ${x.displayName ?? x.name}: ${x.value} ${x.unit} — ${label(x.status)} (${t.daNormalRange} ${x.referenceRange})`));
  }
  if (!d.medicines.length && !d.test_results.length) {
    lines.push('', t.haUnreadable);
  }
  lines.push('', d.overall_summary.plainLanguageOverview);
  if (d.overall_summary.safetyAlert) lines.push('', `**${d.overall_summary.safetyAlert}**`);
  return lines.join('\n');
}

export function HealthAssistant({ language, mode, initialPrompt, onConsumedPrompt, onFindDoctor }: {
  language: string; mode: AiMode; initialPrompt?: string | null; onConsumedPrompt?: () => void;
  onFindDoctor?: (specialist: string) => void;
}) {
  const t = ui(language);
  const [conversationId, setConversationId] = useState(newId);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [chatChoice, setChatChoice] = useState<ChatChoice | null>(readChatChoice);
  // The app language is the default; a choice made here wins until the app language changes.
  const chatLang = chatChoice && chatChoice.app === language ? chatChoice.chat : defaultChatLang(language);
  const setChatLang = (chat: string) => setChatChoice({ app: language, chat });
  const [notice, setNotice] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const speakLang = voiceLang(chatLang, language);
  const speech = useSpeechInput(speakLang, (heard) => setInput((p) => (p ? `${p} ${heard}` : heard)));
  const status = voiceInputMessage(speech, t) ?? notice;
  const showVoiceHelp = speech.error === 'unavailable' || speech.error === 'unsupported' || speech.error === 'offline';

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); }, [messages, busy]);
  useEffect(() => () => stopSpeaking(), []);
  useEffect(() => { if (chatChoice) { try { localStorage.setItem(CHAT_LANG_KEY, JSON.stringify(chatChoice)); } catch { /* ignore */ } } }, [chatChoice]);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => setNotice(null), 6000);
    return () => clearTimeout(id);
  }, [notice]);
  async function send(textArg?: string) {
    const text = (textArg ?? input).trim();
    if (!text || busy) return;
    if (speech.listening) speech.stop();
    setInput('');
    setMessages((m) => [...m, { id: newId(), role: 'user', text, time: now() }]);
    setBusy(true);
    try {
      const r = await api.chat(text, language, conversationId, mode, chatLang);
      setMessages((m) => [...m, { id: newId(), role: 'assistant', text: r.reply, time: now(), meta: r, retryText: r.retry ? text : undefined }]);
    } catch (e) {
      setMessages((m) => [...m, { id: newId(), role: 'assistant', text: errorText(e, t), time: now(), error: true, retryText: text }]);
    } finally {
      setBusy(false);
    }
  }

  // A question handed over from Home or the health check-up is sent once when the assistant opens.
  // (send is read through a ref so the effect always calls the latest version; `handedOver` stops a second
  // send when React runs the effect twice, as it does in development.)
  const sendRef = useRef<(text?: string) => Promise<void>>(async () => {});
  const handedOver = useRef<string | null>(null);
  useEffect(() => { sendRef.current = send; });
  useEffect(() => {
    if (!initialPrompt || handedOver.current === initialPrompt) return;
    handedOver.current = initialPrompt;
    sendRef.current(initialPrompt);
    onConsumedPrompt?.();
  }, [initialPrompt]); // eslint-disable-line react-hooks/exhaustive-deps

  async function onFile(file: File) {
    setMessages((m) => [...m, { id: newId(), role: 'user', text: `${t.haAttached}: ${file.name}`, time: now() }]);
    setBusy(true);
    try {
      const b64 = await fileToBase64(file);
      // the document summary follows the chat language (the app language when the chat is on 'auto')
      const docLang = chatLang === 'auto' ? language : chatLang;
      const d = await api.analyzeDocument(b64, file.type || 'image/jpeg', docLang, 'auto', mode);
      const meta: ChatResponse = {
        reply: '', language: docLang, intent: d.is_prescription ? 'PRESCRIPTION' : 'MEDICAL_REPORT', confidence: d.confidence_score,
        red_flag: d.overall_summary.importantCount > 0, sources: [], engine: d.engine, routing: d.routing,
      };
      setMessages((m) => [...m, { id: newId(), role: 'assistant', text: summariseDocument(d, t), time: now(), meta }]);
    } catch (e) {
      setMessages((m) => [...m, { id: newId(), role: 'assistant', text: errorText(e, t), time: now(), error: true }]);
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    stopSpeaking();
    setMessages([]);
    setConversationId(newId());
  }

  return (
    <div className="card flex h-[calc(100dvh-9rem)] min-h-[520px] flex-col overflow-hidden">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-3 sm:px-5">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand"><MessageCircle /></span>
          <div className="min-w-0">
            <h1 className="text-lg font-bold leading-snug text-ink">{t.assistant}</h1>
            <p className="text-sm leading-snug text-muted">{t.haSubtitle}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <label className="flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-white px-2 text-ink focus-within:border-brand" title={t.chatLanguage}>
            <Languages size={16} className="text-muted" />
            <span className="sr-only">{t.chatLanguage}</span>
            <select value={chatLang} onChange={(e) => setChatLang(e.target.value)} className="max-w-[9.5rem] cursor-pointer bg-transparent py-1 text-sm font-medium focus:outline-none">
              {CHAT_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.code === 'auto' ? t.chatAuto : l.label}</option>)}
            </select>
          </label>
          <button onClick={reset} className="btn-secondary btn-sm" aria-label={t.newChat}><RotateCcw size={16} /> <span className="hidden sm:inline">{t.newChat}</span></button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 space-y-5 overflow-y-auto bg-page px-4 py-5 sm:px-6">
        {messages.length === 0 && (
          <div className="mx-auto max-w-xl space-y-6 pt-6 text-center">
            <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-brand-tint text-brand"><MessageCircle /></span>
            <div>
              <h2 className="text-xl font-semibold text-ink">{t.haHelpTitle}</h2>
              <p className="mt-1 text-base text-muted">{t.haHelpBody}</p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              {t.haSuggestions.map((s) => (
                <button key={s} dir="auto" onClick={() => send(s)} className="rounded-full border border-line bg-white px-4 py-2 text-start text-[15px] text-ink regional-text hover:border-brand hover:text-brand">{s}</button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div key={m.id} className={`flex animate-rise ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[90%] sm:max-w-[75%] ${m.role === 'user' ? 'rounded-2xl rounded-ee-md bg-brand px-4 py-2.5 text-white' : 'w-full'}`}>
              {m.role === 'user' ? (
                <p dir="auto" className="whitespace-pre-wrap text-[15px] regional-text">{m.text}</p>
              ) : m.error ? (
                <ErrorNote message={m.text} onRetry={m.retryText && !busy ? () => send(m.retryText) : undefined} retryLabel={t.retry} />
              ) : (
                <div className={`rounded-2xl rounded-es-md border bg-white px-4 py-3 text-[15px] text-ink ${m.meta?.red_flag ? 'border-crit/40' : 'border-line'}`}>
                  <div dir="auto"><RichText text={m.text} /></div>
                  {m.meta?.red_flag && m.meta.intent === 'EMERGENCY' && (
                    <div className="mt-3"><EmergencyCallButtons lang={language} size="sm" /></div>
                  )}
                  <div className="mt-3 flex items-center gap-2 border-t border-line pt-2">
                    <span className="text-xs text-muted">{m.time}</span>
                    {onFindDoctor && m.meta?.local_prediction?.is_confident && !m.meta.local_prediction.needs_more_info && m.meta.intent === 'SYMPTOM' && (
                      <button onClick={() => onFindDoctor(firstSpecialist(m.meta?.local_prediction?.predictions[0]?.specialist))} className="btn-outline px-3 py-1 text-sm">
                        <MapPin size={16} /> {t.findDoctor}
                      </button>
                    )}
                    {m.retryText && (
                      <button onClick={() => send(m.retryText)} disabled={busy} className="btn-outline px-3 py-1 text-sm">
                        <RotateCcw size={16} /> {t.retry}
                      </button>
                    )}
                    {/* read in the language of the reply (as reported by the server), not the app language */}
                    <span className="ms-auto"><ReadAloudButton text={m.text} lang={m.meta?.language || speakLang} uiLang={language} compact /></span>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        {busy && (
          <div className="flex items-center gap-2 text-[15px] text-muted"><Loader2 className="animate-spin" /> {t.haPreparing}</div>
        )}
        <div ref={endRef} />
      </div>

      {/* Composer */}
      <div className="border-t border-line bg-white p-3 sm:p-4">
        {speech.listening && (
          <p role="status" className="mb-2 flex items-center gap-2 text-sm font-medium text-crit">
            <span className="h-2.5 w-2.5 animate-pulseDot rounded-full bg-crit" aria-hidden /> {speech.method === 'online' ? t.voiceRecording : t.listeningStop}
          </p>
        )}
        {status && !speech.listening && (
          <div role="status" className="mb-2 flex items-start gap-2 rounded-lg border border-line bg-page px-3 py-2 text-sm text-ink">
            {speech.transcribing ? <Loader2 size={16} className="mt-0.5 flex-shrink-0 animate-spin text-brand" /> : <Info size={16} className="mt-0.5 flex-shrink-0 text-brand" />}
            <span className="flex flex-1 flex-col gap-1">
              <span>{status}</span>
              {showVoiceHelp && <VoiceHelp lang={language} />}
            </span>
            {speech.canRetry && (
              <button onClick={speech.retry} className="btn-outline px-2 py-0.5 text-xs"><RotateCcw size={13} /> {t.retry}</button>
            )}
            <button onClick={() => { speech.clearError(); setNotice(null); }} className="text-muted hover:text-ink" aria-label={t.dismiss}><X size={16} /></button>
          </div>
        )}
        <div className="flex items-end gap-2">
          <input ref={fileRef} type="file" accept="image/*,application/pdf" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) onFile(f); }} />
          <button onClick={() => fileRef.current?.click()} disabled={busy} className="btn-ghost h-11 w-11" aria-label={t.haAttach}>
            <Paperclip />
          </button>
          <label htmlFor="chat-input" className="sr-only">{t.askAnything}</label>
          <textarea
            id="chat-input"
            dir="auto"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } }}
            rows={1}
            placeholder={speech.listening ? t.listening : t.askAnything}
            className="input max-h-36 min-h-[44px] flex-1 resize-none regional-text"
          />
          <button
            onClick={speech.toggle}
            disabled={speech.transcribing}
            aria-pressed={speech.listening}
            aria-label={speech.listening ? t.voiceStop : t.voiceStart}
            className={`h-11 w-11 ${speech.listening ? 'btn-ghost bg-crit text-white hover:bg-crit-hover hover:text-white' : 'btn-ghost'}`}
          >
            {speech.listening ? <MicOff className="animate-pulseDot" /> : <Mic />}
          </button>
          <button onClick={() => send()} disabled={!input.trim() || busy} className="btn-primary h-11 w-11 px-0" aria-label={t.send}>
            <Send size={18} />
          </button>
        </div>
        <div className="mt-2 flex flex-wrap items-start justify-center gap-x-3 gap-y-1 text-center text-xs text-muted">
          <p>{t.disclaimer}</p>
          <VoiceHelp lang={language} />
        </div>
      </div>
    </div>
  );
}
