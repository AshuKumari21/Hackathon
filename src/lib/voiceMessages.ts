/** Plain, translated messages for read-aloud and voice-input states. */
import type { Strings } from './i18n';
import type { VoiceIssue } from './voice';
import type { SpeechInputError } from '../components/useSpeechInput';

/** Message for a read-aloud problem, in the interface language. */
export function voiceIssueText(issue: VoiceIssue, t: Strings): string {
  return {
    busy: t.voiceBusy, unreachable: t.voiceUnreachable, unavailable: t.voiceUnavailable, offline: t.voiceOffline,
    other: t.voiceUnavailable,
  }[issue];
}

/** Message for a voice-input state / problem, in the interface language (null = nothing to show). */
export function voiceInputMessage(s: { error: SpeechInputError | null; listening: boolean; transcribing: boolean; method: string | null; checkText: boolean }, t: Strings): string | null {
  if (s.error) {
    return {
      unsupported: t.voiceUnsupported, denied: t.voiceDenied, nomic: t.voiceNoMic, 'no-speech': t.voiceNoSpeech,
      network: t.voiceNetwork, offline: t.voiceNetwork, busy: t.voiceBusy, unreachable: t.voiceUnreachable,
      unavailable: t.voiceUnavailable, other: t.voiceOther,
    }[s.error];
  }
  if (s.transcribing) return t.voiceTranscribing;
  if (s.listening && s.method === 'online') return t.voiceRecording;
  if (s.checkText) return t.voiceCheckText;
  return null;
}
