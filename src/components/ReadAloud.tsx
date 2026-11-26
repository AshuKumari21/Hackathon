import { useEffect, useRef, useState } from 'react';
import { HelpCircle, Loader2, RotateCcw, Square, Volume2 } from 'lucide-react';
import { ui } from '../lib/i18n';
import { speakText, type SpeakHandle, type VoiceIssue } from '../lib/voice';
import { voiceIssueText } from '../lib/voiceMessages';

/** How to add voices to the device (Windows / Android). */
export function VoiceHelp({ lang, open = false }: { lang: string; open?: boolean }) {
  const t = ui(lang);
  return (
    <details open={open} className="group text-sm text-muted">
      <summary className="inline-flex cursor-pointer list-none items-center gap-1 font-medium text-brand hover:underline">
        <HelpCircle size={15} aria-hidden /> {t.voiceHelpTitle}
      </summary>
      <div className="mt-2 space-y-1.5 rounded-lg border border-line bg-page p-3 text-ink">
        <p>{t.voiceHelpIntro}</p>
        <p dir="auto">{t.voiceHelpWindows}</p>
        <p dir="auto">{t.voiceHelpAndroid}</p>
      </div>
    </details>
  );
}

/**
 * Read-aloud button: device voice for the language, otherwise the online voice (with a loading state), otherwise a
 * clear message. Shows a stop button while playing. `lang` is the language the text is written in.
 */
export function ReadAloudButton({ text, lang, uiLang, className = 'btn-ghost px-2 py-1 text-sm', compact = false }: {
  text: string; lang: string; uiLang: string; className?: string; compact?: boolean;
}) {
  const t = ui(uiLang);
  const [state, setState] = useState<'idle' | 'loading' | 'playing'>('idle');
  const [issue, setIssue] = useState<VoiceIssue | null>(null);
  const handle = useRef<SpeakHandle | null>(null);

  // stop the audio when the button goes away (parents give it a new `key` when the text or language changes)
  useEffect(() => () => handle.current?.stop(), []);

  const play = () => {
    setIssue(null);
    handle.current = speakText(text, lang, {
      onLoading: () => setState('loading'),
      onStart: () => setState('playing'),
      onEnd: () => setState('idle'),
      onIssue: (i) => { setState('idle'); setIssue(i); },
    });
  };
  const toggle = () => {
    if (state !== 'idle') { handle.current?.stop(); handle.current = null; setState('idle'); return; }
    play();
  };
  const label = state === 'loading' ? t.voicePreparing : state === 'playing' ? t.stopReading : t.readAloud;
  return (
    <span className="inline-flex flex-col items-end gap-1">
      <button onClick={toggle} className={className} aria-label={label} aria-busy={state === 'loading'}>
        {state === 'loading' ? <Loader2 size={18} className="animate-spin" /> : state === 'playing' ? <Square size={16} /> : <Volume2 size={18} />}
        <span className={compact ? 'hidden sm:inline' : ''}>{label}</span>
      </button>
      {issue && (
        <span role="status" className="flex max-w-xs flex-wrap items-center justify-end gap-2 text-end text-xs text-muted">
          <span>{voiceIssueText(issue, t)}</span>
          {issue === 'busy' || issue === 'unreachable'
            ? <button onClick={play} className="btn-outline px-2 py-0.5 text-xs"><RotateCcw size={13} /> {t.retry}</button>
            : <VoiceHelp lang={uiLang} />}
        </span>
      )}
    </span>
  );
}
