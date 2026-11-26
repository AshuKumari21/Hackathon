/**
 * Interface language support — 14 languages.
 *
 * English (src/locales/en.json) is the source and is always bundled. Every other language is a JSON file with exactly
 * the same keys, downloaded only when that language is chosen. All non-English files are machine translated and need
 * native-speaker review (see TRANSLATIONS.md).
 */
import en from '../locales/en.json';

export type Strings = typeof en;

// English is bundled above; every other language is a separate file loaded on demand.
const loaders = import.meta.glob<{ default: Strings }>(['../locales/*.json', '!../locales/en.json']);
const cache: Record<string, Strings> = { en };

/** Languages offered in the app's language menu (landing page and inside the app). */
export const UI_LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'bn', label: 'বাংলা' },
  { code: 'te', label: 'తెలుగు' },
  { code: 'mr', label: 'मराठी' },
  { code: 'ta', label: 'தமிழ்' },
  { code: 'gu', label: 'ગુજરાતી' },
  { code: 'kn', label: 'ಕನ್ನಡ' },
  { code: 'ml', label: 'മലയാളം' },
  { code: 'pa', label: 'ਪੰਜਾਬੀ' },
  { code: 'or', label: 'ଓଡ଼ିଆ' },
  { code: 'as', label: 'অসমীয়া' },
  { code: 'ur', label: 'اردو' },
  { code: 'bho', label: 'भोजपुरी' },
] as const;

const LANGUAGE_KEY = 'bharatAI_language';
const CODES = UI_LANGUAGES.map((l) => l.code) as readonly string[];

/** The language chosen last time (remembered across page reloads), or English. */
export function storedLanguage(): string {
  try {
    const v = localStorage.getItem(LANGUAGE_KEY);
    if (v && CODES.includes(v)) return v;
  } catch { /* storage unavailable */ }
  return 'en';
}

export function rememberLanguage(code: string) {
  try { localStorage.setItem(LANGUAGE_KEY, code); } catch { /* ignore */ }
}

/** Download a language file once. Resolves when ui(code) will return it. */
export async function loadLocale(code: string): Promise<void> {
  if (cache[code]) return;
  const load = loaders[`../locales/${code}.json`];
  if (!load) return;
  try {
    // English underneath: a key missing in a translation shows in English, never as an empty label
    cache[code] = { ...en, ...(await load()).default } as Strings;
  } catch { /* network error: the interface stays in the current language */ }
}

/** Strings for a language (call loadLocale first; until then English is returned). */
export const ui = (lang: string): Strings => cache[lang] ?? en;

/** Urdu is written right to left — the whole layout is mirrored. */
export const isRtl = (lang: string) => lang === 'ur';

/** Devanagari readers (Hindi, Bhojpuri, Marathi) get the Hindi version of server content such as disease names. */
export const isHindi = (lang: string) => lang === 'hi' || lang === 'bho' || lang === 'mr';

/** Fill {placeholders}: fmt('Within {km} km', { km: 5 }). */
export function fmt(s: string, vars: Record<string, string | number>): string {
  return s.replace(/\{(\w+)\}/g, (m, k: string) => (k in vars ? String(vars[k]) : m));
}

/** Speech locale for an interface or chat language (Hinglish and Bhojpuri use Hindi recognition / voices). */
export function speechLocale(code: string): string {
  if (code === 'hinglish' || code === 'bho') return 'hi-IN';
  return `${code}-IN`;
}
