/**
 * Read-aloud in the user's language, for all 14 app languages:
 *   1. a voice built into the browser / device for that language (Bhojpuri and Hinglish may use a Hindi voice);
 *   2. otherwise the online voice (POST /api/voice/speak — Gemini, first ~600 characters, cached on the server);
 *   3. otherwise a clear message — the text is NEVER read with a voice of another language.
 * Offline, only voices installed on the device can be used.
 */
import { VoiceError, voiceApi, type VoiceFailure } from './api';
import { cleanTextForSpeech } from '../utils/speechUtils';

/** Why read-aloud or voice input could not be used — screens show a translated message for it. */
export type VoiceIssue = VoiceFailure | 'other';

export interface SpeakCallbacks {
  /** the online voice is being prepared (show a loading state) */
  onLoading?: () => void;
  onStart?: () => void;
  onEnd?: () => void;
  onIssue?: (issue: VoiceIssue) => void;
}

export interface SpeakHandle { stop: () => void }

/** Language whose voice may read this app language. */
function voiceLanguages(lang: string): string[] {
  if (lang === 'bho') return ['hi'];
  if (lang === 'hinglish') return ['hi', 'en']; // Hinglish is written in Latin letters
  return [lang];
}

function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return Promise.resolve([]);
  const now = window.speechSynthesis.getVoices();
  if (now.length) return Promise.resolve(now);
  return new Promise((resolve) => {
    const done = () => { window.speechSynthesis.removeEventListener('voiceschanged', done); resolve(window.speechSynthesis.getVoices()); };
    window.speechSynthesis.addEventListener('voiceschanged', done);
    setTimeout(done, 1200); // some browsers never fire voiceschanged
  });
}

/** A device / browser voice that really speaks `lang` (matched by language code only — never a guess). */
export function pickBrowserVoice(lang: string, voices: SpeechSynthesisVoice[], online: boolean): SpeechSynthesisVoice | null {
  const usable = voices.filter((v) => online || v.localService); // online voices do not work without internet
  for (const code of voiceLanguages(lang)) {
    const same = usable.filter((v) => v.lang.toLowerCase().replace('_', '-').split('-')[0] === code);
    if (!same.length) continue;
    return same.find((v) => v.lang.toLowerCase().replace('_', '-') === `${code}-in`)
      ?? same.find((v) => v.localService) ?? same[0];
  }
  return null;
}

/** Most text read by the online voice (the server enforces the same limit). */
export const ONLINE_SPEAK_LIMIT = 600;
const FIRST_CHUNK = 180; // short first piece: audio starts after a few seconds
const NEXT_CHUNK = 260;  // later pieces are prepared while the previous one plays (each request stays < ~10 s)

/** Up to ~600 characters, cut at a sentence end, split into pieces at sentence ends (or commas / spaces). */
export function onlineSpeechChunks(text: string): string[] {
  let t = text.trim();
  if (t.length > ONLINE_SPEAK_LIMIT) {
    const cut = t.slice(0, ONLINE_SPEAK_LIMIT);
    const end = Math.max(...['. ', '! ', '? ', '। ', '۔ '].map((p) => cut.lastIndexOf(p)));
    t = end > ONLINE_SPEAK_LIMIT / 2 ? cut.slice(0, end + 1) : `${cut.slice(0, cut.lastIndexOf(' '))}…`;
  }
  const sentences = t.match(/[^.!?।॥۔]+[.!?।॥۔]*\s*/g) ?? [t];
  const chunks: string[] = [];
  let cur = '';
  for (const raw of sentences) {
    const max = chunks.length === 0 ? FIRST_CHUNK : NEXT_CHUNK;
    let s = raw;
    while (s.length > max) { // a very long sentence: break at a comma or space
      const at = Math.max(s.lastIndexOf(', ', max), s.lastIndexOf(' ', max));
      const cutAt = at > max / 3 ? at + 1 : max;
      if (cur) { chunks.push(cur.trim()); cur = ''; }
      chunks.push(s.slice(0, cutAt).trim());
      s = s.slice(cutAt);
    }
    if ((cur + s).length > (chunks.length === 0 ? FIRST_CHUNK : NEXT_CHUNK) && cur) { chunks.push(cur.trim()); cur = ''; }
    cur += s;
  }
  if (cur.trim()) chunks.push(cur.trim());
  return chunks.filter(Boolean);
}

let current: SpeakHandle | null = null;

/** Stop whatever is being read aloud. */
export function stopSpeaking(): void {
  current?.stop();
  current = null;
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) window.speechSynthesis.cancel();
}

/** Read `text` aloud in `lang`. Returns a handle with stop(). Callbacks report loading / start / end / issue. */
export function speakText(text: string, lang: string, cb: SpeakCallbacks = {}): SpeakHandle {
  stopSpeaking();
  let stopped = false;
  let audio: HTMLAudioElement | null = null;
  let url: string | null = null;
  const ctrl = new AbortController();
  const release = () => { if (url) { URL.revokeObjectURL(url); url = null; } };
  const finish = () => { release(); if (current === handle) current = null; };

  const handle: SpeakHandle = {
    stop: () => {
      if (stopped) return;
      stopped = true;
      ctrl.abort();
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) window.speechSynthesis.cancel();
      if (audio) { audio.pause(); audio.src = ''; }
      finish();
      cb.onEnd?.();
    },
  };
  current = handle;

  // Online voice: the text is read in short pieces — the first starts quickly, the next is prepared while one plays.
  const viaServer = async () => {
    cb.onLoading?.();
    const chunks = onlineSpeechChunks(cleanTextForSpeech(text));
    const fetchChunk = (i: number) => voiceApi.speak(chunks[i], lang, ctrl.signal);
    let next: Promise<Blob> | null = chunks.length ? fetchChunk(0) : null;
    try {
      for (let i = 0; i < chunks.length && next; i++) {
        const blob = await next;
        if (stopped) return;
        next = i + 1 < chunks.length ? fetchChunk(i + 1) : null;
        next?.catch(() => { /* reported when it is awaited */ });
        release();
        url = URL.createObjectURL(blob);
        audio = new Audio(url);
        const ended = new Promise<void>((resolve, reject) => {
          audio!.onended = () => resolve();
          audio!.onerror = () => reject(new Error('playback'));
        });
        await audio.play();
        if (i === 0 && !stopped) cb.onStart?.();
        await ended;
        if (stopped) return;
      }
      finish();
      cb.onEnd?.();
    } catch (e) {
      if (stopped) return;
      finish();
      cb.onIssue?.(e instanceof VoiceError ? e.failure : 'other');
    }
  };

  void (async () => {
    const spoken = cleanTextForSpeech(text);
    if (!spoken) { finish(); cb.onEnd?.(); return; }
    const online = typeof navigator === 'undefined' || navigator.onLine;
    const voice = pickBrowserVoice(lang, await loadVoices(), online);
    if (stopped) return;
    if (voice) {
      const u = new SpeechSynthesisUtterance(spoken);
      u.voice = voice;
      u.lang = voice.lang;
      u.rate = 0.95;
      let started = false;
      let keepAlive: ReturnType<typeof setInterval> | null = null;
      const clear = () => { if (keepAlive) clearInterval(keepAlive); keepAlive = null; };
      u.onstart = () => {
        started = true;
        cb.onStart?.();
        // Chromium pauses long utterances after ~15 s; nudge it.
        keepAlive = setInterval(() => { if (window.speechSynthesis.speaking) { window.speechSynthesis.pause(); window.speechSynthesis.resume(); } }, 10000);
      };
      u.onend = () => { clear(); if (!stopped) { finish(); cb.onEnd?.(); } };
      u.onerror = (e) => {
        clear();
        if (stopped || e.error === 'canceled' || e.error === 'interrupted') return;
        // an online browser voice that could not start: try the online voice of the app instead
        if (!started && navigator.onLine) void viaServer();
        else { finish(); cb.onIssue?.(navigator.onLine ? 'other' : 'offline'); }
      };
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
      return;
    }
    if (!online) { finish(); cb.onIssue?.('offline'); return; } // no installed voice for this language
    await viaServer();
  })();

  return handle;
}
