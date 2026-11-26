import type { Reminder } from './storage';

/** When to take a medicine — stored as a code so the words follow the current app language. */
export type TimingCode = 'before_food' | 'after_food' | 'empty_stomach' | 'at_night' | 'with_food';
export const TIMING_CODES: TimingCode[] = ['before_food', 'after_food', 'empty_stomach', 'at_night', 'with_food'];

/**
 * The words for each timing in the 14 app languages — the same translations the server uses for prescriptions
 * (backend/knowledge/i18n/content/<lang>.json -> rx_timing; machine translated, see TRANSLATIONS.md).
 * All languages are kept here (not in the lazily loaded locale files) so old reminders written in any language can be
 * recognised when they are migrated.
 */
const LABELS: Record<string, Record<TimingCode, string>> = {
  en: { before_food: 'Before food', after_food: 'After food', empty_stomach: 'Empty stomach', at_night: 'At night', with_food: 'With food' },
  hi: { before_food: 'खाने से पहले', after_food: 'खाने के बाद', empty_stomach: 'खाली पेट', at_night: 'रात में', with_food: 'खाने के साथ' },
  bn: { before_food: 'খাওয়ার আগে', after_food: 'খাওয়ার পরে', empty_stomach: 'খালি পেটে', at_night: 'রাতে', with_food: 'খাওয়ার সঙ্গে' },
  te: { before_food: 'భోజనానికి ముందు', after_food: 'భోజనం తర్వాత', empty_stomach: 'ఖాళీ కడుపుతో (పరగడుపున)', at_night: 'రాత్రిపూట', with_food: 'భోజనంతో పాటు' },
  mr: { before_food: 'जेवणाआधी', after_food: 'जेवणानंतर', empty_stomach: 'उपाशीपोटी', at_night: 'रात्री', with_food: 'जेवणासोबत' },
  ta: { before_food: 'சாப்பாட்டுக்கு முன்', after_food: 'சாப்பாட்டுக்குப் பின்', empty_stomach: 'வெறும் வயிற்றில்', at_night: 'இரவில்', with_food: 'சாப்பாட்டுடன்' },
  gu: { before_food: 'જમ્યા પહેલાં', after_food: 'જમ્યા પછી', empty_stomach: 'ખાલી પેટે', at_night: 'રાત્રે', with_food: 'જમવાની સાથે' },
  kn: { before_food: 'ಊಟದ ಮೊದಲು', after_food: 'ಊಟದ ನಂತರ', empty_stomach: 'ಖಾಲಿ ಹೊಟ್ಟೆಯಲ್ಲಿ', at_night: 'ರಾತ್ರಿ', with_food: 'ಊಟದ ಜೊತೆ' },
  ml: { before_food: 'ഭക്ഷണത്തിന് മുമ്പ്', after_food: 'ഭക്ഷണത്തിന് ശേഷം', empty_stomach: 'വെറുംവയറ്റിൽ', at_night: 'രാത്രിയിൽ', with_food: 'ഭക്ഷണത്തോടൊപ്പം' },
  pa: { before_food: 'ਖਾਣੇ ਤੋਂ ਪਹਿਲਾਂ', after_food: 'ਖਾਣੇ ਤੋਂ ਬਾਅਦ', empty_stomach: 'ਖਾਲੀ ਪੇਟ', at_night: 'ਰਾਤ ਨੂੰ', with_food: 'ਖਾਣੇ ਦੇ ਨਾਲ' },
  or: { before_food: 'ଖାଇବା ଆଗରୁ', after_food: 'ଖାଇବା ପରେ', empty_stomach: 'ଖାଲି ପେଟରେ', at_night: 'ରାତିରେ', with_food: 'ଖାଇବା ସହିତ' },
  as: { before_food: 'খোৱাৰ আগতে', after_food: 'খোৱাৰ পিছত', empty_stomach: 'খালী পেটত', at_night: 'ৰাতি', with_food: 'খোৱাৰ লগত' },
  ur: { before_food: 'کھانے سے پہلے', after_food: 'کھانے کے بعد', empty_stomach: 'خالی پیٹ', at_night: 'رات کو', with_food: 'کھانے کے ساتھ' },
  bho: { before_food: 'खाना से पहिले', after_food: 'खाना के बाद', empty_stomach: 'खाली पेट', at_night: 'रात में', with_food: 'खाना के साथे' },
};

/** English wording a prescription (or the online helper) may use for the same timings. */
const ENGLISH_ALIASES: [RegExp, TimingCode][] = [
  [/^(a\.?c\.?|before\s+(food|meals?|breakfast|lunch|dinner|eating))$/i, 'before_food'],
  [/^(p\.?c\.?|after\s+(food|meals?|breakfast|lunch|dinner|eating))$/i, 'after_food'],
  [/^(on\s+an?\s+)?empty\s+stomach$/i, 'empty_stomach'],
  [/^(at\s+)?(night|bedtime)$/i, 'at_night'],
  [/^with\s+(food|meals?)$/i, 'with_food'],
];

const norm = (s: string) => s.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase();

export const timingLabel = (code: TimingCode, lang: string): string => (LABELS[lang] ?? LABELS.en)[code] ?? LABELS.en[code];

/** The code for a timing label written in any of the 14 languages (or common English wording), else null. */
export function timingCode(label: string | undefined | null): TimingCode | null {
  const want = norm(label ?? '');
  if (!want) return null;
  for (const byCode of Object.values(LABELS)) {
    const hit = TIMING_CODES.find((c) => norm(byCode[c]) === want);
    if (hit) return hit;
  }
  return ENGLISH_ALIASES.find(([re]) => re.test(want))?.[1] ?? null;
}

/** The line shown under a reminder: strength as printed · when to take it (current language) · the user's own note. */
export function reminderDetail(r: Pick<Reminder, 'dosage' | 'timing' | 'note'>, lang: string): string {
  return [r.dosage, r.timing ? timingLabel(r.timing, lang) : '', r.note].filter(Boolean).join(' · ');
}

/** A reminder as found in storage: older ones have no `dosage` / `timing` yet. */
export type StoredReminder = Omit<Reminder, 'dosage' | 'timing'> & Partial<Pick<Reminder, 'dosage' | 'timing'>>;

/** A strength as printed on a prescription ("625 mg", "10mg", "1 tab") — plain Latin text with a number in it. */
const PRINTED_STRENGTH = /^[\x20-\x7E]*\d[\x20-\x7E]*$/;

/**
 * Reminders saved before timings were stored as codes kept one note such as "625 mg · کھانے کے بعد" (strength and
 * timing in the language active at the time). Such a note is split into `dosage` + `timing` only when EVERY part is
 * recognised; any other note — anything the user typed by hand — is kept exactly as it is.
 */
export function migrateReminder(saved: StoredReminder): Reminder {
  if (saved.dosage !== undefined && saved.timing !== undefined) return saved as Reminder; // already the new shape
  const r = saved as Reminder;
  const base: Reminder = { ...r, dosage: '', timing: null };
  const parts = (r.note ?? '').split(' · ').map((p) => p.trim()).filter(Boolean);
  if (!parts.length || parts.length > 2) return base;
  let dosage = '';
  let timing: TimingCode | null = null;
  for (const [i, p] of parts.entries()) {
    const code = timingCode(p);
    if (code && !timing) timing = code;
    else if (i === 0 && PRINTED_STRENGTH.test(p)) dosage = p;
    else return base; // something else is in the note: leave it untouched
  }
  return { ...r, dosage, timing, note: '' };
}
