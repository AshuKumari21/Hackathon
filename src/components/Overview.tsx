import { useState, type FormEvent, type KeyboardEvent } from 'react';
import { Loader2, Mic, MicOff, Send, Siren } from 'lucide-react';
import { ui } from '../lib/i18n';
import { voiceInputMessage } from '../lib/voiceMessages';
import type { NavTab } from '../types';
import { HealthTip } from './HealthTip';
import { LatestResults, TodayMedicines } from './HomeToday';
import { QuickChecks } from './QuickChecks';
import { VoiceHelp } from './ReadAloud';
import { EmergencyCallButtons } from './ui';
import { useSpeechInput } from './useSpeechInput';

/**
 * Patient home — personal, not a second menu: ask a question, today's medicines, latest saved results,
 * quick checks, the tip of the day and emergency numbers. All data comes from the user's own records.
 */
export function Overview({ language, onNavigate, onOpenSos, onAsk, onOpenRecord }: {
  language: string; onNavigate: (t: NavTab) => void; onOpenSos: () => void;
  onAsk: (text: string) => void; onOpenRecord: (id: string) => void;
}) {
  const t = ui(language);
  const [text, setText] = useState('');
  const speech = useSpeechInput(language, (heard) => setText((p) => (p ? `${p} ${heard}` : heard)));
  const voiceMsg = voiceInputMessage(speech, t);
  const ready = text.trim().length >= 2;

  const send = (e?: FormEvent) => {
    e?.preventDefault();
    if (ready) onAsk(text.trim());
  };
  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); }
  };

  return (
    <div className="space-y-6">
      <section className="space-y-4">
        <div>
          <h1 className="page-title">{t.ovGreeting}</h1>
          <p className="mt-1 text-lg text-muted">{t.ovHelp}</p>
        </div>
        <form onSubmit={send} className="card-raised space-y-2 p-3 sm:p-4">
          <label htmlFor="home-ask" className="sr-only">{t.homeAskLabel}</label>
          {/* the text box follows the writing direction of what is typed (dir=auto), so the buttons sit below it, not inside */}
          <textarea id="home-ask" dir="auto" rows={2} value={text} onChange={(e) => setText(e.target.value)} onKeyDown={onKey}
            placeholder={t.homeAskPlaceholder} className="input resize-none text-lg regional-text" />
          <div className="flex items-center gap-2">
            <div className="min-w-0 flex-1 text-sm">
              {speech.listening && <p role="status" className="font-medium text-crit">{speech.method === 'online' ? t.voiceRecording : t.listening}</p>}
              {voiceMsg && !speech.listening && (
                <div role="status" className="flex flex-wrap items-center gap-2 text-muted">
                  {speech.transcribing && <Loader2 size={16} className="animate-spin text-brand" />}
                  <span>{voiceMsg}</span>
                  {speech.canRetry && <button type="button" onClick={speech.retry} className="btn-outline px-2 py-0.5 text-xs">{t.retry}</button>}
                  {(speech.error === 'unavailable' || speech.error === 'unsupported' || speech.error === 'offline') && <VoiceHelp lang={language} />}
                </div>
              )}
              {!speech.listening && !voiceMsg && <p className="text-muted">{t.homeAskHint}</p>}
            </div>
            {speech.supported && (
              <button type="button" onClick={speech.toggle} disabled={speech.transcribing} aria-pressed={speech.listening}
                aria-label={speech.listening ? t.pcSpeakStop : t.pcSpeak}
                className={`flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-lg border ${speech.listening ? 'border-crit/30 bg-crit-tint text-crit' : 'border-line bg-white text-ink hover:bg-page'}`}>
                {speech.listening ? <MicOff className="animate-pulseDot" /> : <Mic />}
              </button>
            )}
            <button type="submit" disabled={!ready} className="btn-primary h-11 w-11 flex-shrink-0 p-0" aria-label={t.send}>
              <Send size={20} className="rtl:-scale-x-100" />
            </button>
          </div>
        </form>
      </section>

      <div className="grid items-start gap-6 lg:grid-cols-2">
        <TodayMedicines language={language} onNavigate={onNavigate} />
        <LatestResults language={language} onNavigate={onNavigate} onOpenRecord={onOpenRecord} />
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-2">
        <QuickChecks language={language} />
        <HealthTip language={language} />
      </div>

      <section className="card flex flex-col gap-3 border-crit/25 p-4 sm:flex-row sm:items-center sm:justify-between" aria-labelledby="emergency-title">
        <div className="flex items-start gap-3">
          <span className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-crit-tint text-crit"><Siren size={20} /></span>
          <div className="min-w-0">
            <h2 id="emergency-title" className="font-semibold text-ink">{t.ovEmergencyTitle}</h2>
            <p className="text-sm text-muted">{t.ovEmergencyBody}</p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <EmergencyCallButtons lang={language} size="sm" />
          <button onClick={onOpenSos} className="btn-ghost text-sm">{t.ovSeeSigns}</button>
        </div>
      </section>
    </div>
  );
}
