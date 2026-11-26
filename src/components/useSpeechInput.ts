import { useCallback, useEffect, useRef, useState } from 'react';
import { VoiceError, voiceApi } from '../lib/api';
import { speechLocale } from '../lib/i18n';

/* Minimal typing for the Web Speech API (Chrome / Edge / Android). */
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error?: string }) => void) | null;
  start: () => void;
  stop: () => void;
}
type RecognitionCtor = (new () => SpeechRecognitionLike) & {
  available?: (o: { langs: string[]; processLocally: boolean }) => Promise<string>;
};

/** Why voice input could not be used — shown to the user as a friendly message. */
export type SpeechInputError = 'unsupported' | 'denied' | 'nomic' | 'no-speech' | 'network' | 'offline' | 'busy'
  | 'unreachable' | 'unavailable' | 'other';

/** Longest recording sent to the online helper. */
export const MAX_RECORDING_MS = 30000;
const RECORDING_TYPES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4'];

function getRecognition(): RecognitionCtor | null {
  const w = window as unknown as Record<string, unknown>;
  return (w.SpeechRecognition || w.webkitSpeechRecognition || null) as RecognitionCtor | null;
}

function blobToBase64(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(',')[1] ?? '');
    r.onerror = () => reject(r.error);
    r.readAsDataURL(blob);
  });
}

/**
 * Voice input in an app language ('en', 'hi', 'ta', 'bho', 'hinglish', …):
 *   1. the browser's speech recognition with that language's locale, when the browser supports it;
 *   2. otherwise the microphone is recorded (max 30 s) and the online helper turns it into text
 *      (POST /api/voice/transcribe — the server never stores the recording).
 * The text goes to `onText` so it lands in the input box for the user to check before sending.
 * Tap once to start, tap again to stop.
 */
export function useSpeechInput(lang: string, onText: (text: string) => void) {
  const locale = speechLocale(lang);
  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState<SpeechInputError | null>(null);
  const [method, setMethod] = useState<'browser' | 'online' | null>(null);
  /** true after an online transcription: the user should check the text before sending */
  const [checkText, setCheckText] = useState(false);
  const [canRetry, setCanRetry] = useState(false);
  const recRef = useRef<SpeechRecognitionLike | null>(null);
  const mediaRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastRecording = useRef<Blob | null>(null); // kept only in this browser tab, for "Try again"
  const useRecorder = useRef(false); // the browser cannot recognise this language -> record instead
  const cbRef = useRef(onText);
  useEffect(() => { cbRef.current = onText; }, [onText]);
  const hasRecorder = typeof window !== 'undefined' && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined';
  const supported = typeof window !== 'undefined' && (!!getRecognition() || hasRecorder);

  const send = useCallback(async (blob: Blob) => {
    setTranscribing(true);
    setCanRetry(false);
    try {
      const { text } = await voiceApi.transcribe(await blobToBase64(blob), blob.type || 'audio/webm', lang);
      lastRecording.current = null; // done with it
      if (text.trim()) { cbRef.current(text.trim()); setCheckText(true); } else setError('no-speech');
    } catch (e) {
      const f = e instanceof VoiceError ? e.failure : 'unreachable';
      setError(f);
      setCanRetry(f === 'busy' || f === 'unreachable');
      if (f !== 'busy' && f !== 'unreachable') lastRecording.current = null;
    } finally {
      setTranscribing(false);
    }
  }, [lang]);

  const startRecording = useCallback(async () => {
    if (!navigator.onLine) { setError('offline'); return; } // the online helper is needed for this language
    if (!hasRecorder) { setError('unsupported'); return; }
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (e) {
      const name = (e as DOMException)?.name;
      setError(name === 'NotAllowedError' || name === 'SecurityError' ? 'denied'
        : name === 'NotFoundError' || name === 'OverconstrainedError' ? 'nomic' : 'other');
      return;
    }
    streamRef.current = stream;
    const type = RECORDING_TYPES.find((m) => MediaRecorder.isTypeSupported(m));
    const rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const chunks: Blob[] = [];
    rec.ondataavailable = (ev) => { if (ev.data.size) chunks.push(ev.data); };
    rec.onstop = () => {
      if (timerRef.current) clearTimeout(timerRef.current);
      stream.getTracks().forEach((tr) => tr.stop());
      streamRef.current = null;
      setListening(false);
      mediaRef.current = null;
      const blob = new Blob(chunks, { type: rec.mimeType || type || 'audio/webm' });
      chunks.length = 0;
      if (blob.size < 1000) { setError('no-speech'); return; }
      lastRecording.current = blob;
      void send(blob);
    };
    mediaRef.current = rec;
    setMethod('online');
    rec.start();
    setListening(true);
    timerRef.current = setTimeout(() => { if (rec.state === 'recording') rec.stop(); }, MAX_RECORDING_MS);
  }, [hasRecorder, send]);

  const startBrowser = useCallback((Rec: RecognitionCtor) => {
    const rec = new Rec();
    rec.lang = locale;
    rec.interimResults = false;
    rec.continuous = false;
    rec.onresult = (e) => {
      const txt = Array.from(e.results).map((r) => r[0].transcript).join(' ');
      if (txt.trim()) cbRef.current(txt.trim());
    };
    rec.onend = () => setListening(false);
    rec.onerror = (e) => {
      setListening(false);
      const code = e?.error ?? '';
      if (code === 'aborted') return;
      if (code === 'language-not-supported' || (code === 'network' && navigator.onLine)) {
        // the browser's recognition cannot do this language (or its service is unreachable): record instead
        useRecorder.current = true;
        void startRecording();
        return;
      }
      setError(code === 'not-allowed' ? 'denied' : code === 'service-not-allowed' ? 'unavailable'
        : code === 'audio-capture' ? 'nomic' : code === 'no-speech' ? 'no-speech'
        : code === 'network' ? 'offline' : 'other');
    };
    recRef.current = rec;
    setMethod('browser');
    try {
      rec.start();
      setListening(true);
    } catch {
      setError('other');
    }
  }, [locale, startRecording]);

  const start = useCallback(async () => {
    setError(null);
    setCheckText(false);
    setCanRetry(false);
    lastRecording.current = null;
    const Rec = getRecognition();
    if (Rec && !useRecorder.current) {
      if (Rec.available) {
        try {
          const a = await Rec.available({ langs: [locale], processLocally: !navigator.onLine });
          if (a === 'unavailable') {
            if (!navigator.onLine) { setError('offline'); return; }
            useRecorder.current = true;
          }
        } catch { /* older browsers: just try */ }
      }
      if (!useRecorder.current) { startBrowser(Rec); return; }
    }
    await startRecording();
  }, [locale, startBrowser, startRecording]);

  const stop = useCallback(() => {
    recRef.current?.stop();
    if (mediaRef.current?.state === 'recording') mediaRef.current.stop(); // sends the recording
    setListening(false);
  }, []);

  const toggle = useCallback(() => { if (listening) stop(); else void start(); }, [listening, start, stop]);
  const clearError = useCallback(() => { setError(null); setCheckText(false); setCanRetry(false); }, []);
  /** Send the same recording again (after "online helper busy"). */
  const retry = useCallback(() => {
    setError(null);
    if (lastRecording.current) void send(lastRecording.current);
  }, [send]);

  // A new language may be recognised by the browser again; stop and forget everything on change / unmount.
  useEffect(() => {
    useRecorder.current = false;
    return () => {
      recRef.current?.stop();
      if (mediaRef.current?.state === 'recording') { mediaRef.current.onstop = null; mediaRef.current.stop(); }
      streamRef.current?.getTracks().forEach((tr) => tr.stop()); // release the microphone
      streamRef.current = null;
      if (timerRef.current) clearTimeout(timerRef.current);
      lastRecording.current = null;
    };
  }, [locale]);

  return { supported, listening, transcribing, error, method, checkText, canRetry, start, stop, toggle, clearError, retry };
}
