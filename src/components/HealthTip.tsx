import { useState } from 'react';
import { Lightbulb } from 'lucide-react';
import { ui, type Strings } from '../lib/i18n';
import { ReadAloudButton } from './ReadAloud';

/** 32 everyday tips (locale keys tip1 … tip32), one per day. */
const TIPS = Array.from({ length: 32 }, (_, i) => `tip${i + 1}` as keyof Strings);
/** Season tips by month (1 = January). June is both hot and rainy, so it gets both. */
const SEASONS: { months: number[]; keys: (keyof Strings)[] }[] = [
  { months: [6, 7, 8, 9], keys: ['tipRain1', 'tipRain2', 'tipRain3'] },          // monsoon: dengue / malaria, clean water
  { months: [4, 5, 6], keys: ['tipHeat1', 'tipHeat2', 'tipHeat3'] },             // summer: heat stroke, water
  { months: [12, 1, 2], keys: ['tipCold1', 'tipCold2', 'tipCold3', 'tipCold4'] }, // winter: cold, flu, asthma
];

/** Same tip all day for everyone; the next one tomorrow. */
function tipsFor(day: Date): { tip: keyof Strings; season: keyof Strings | null } {
  const n = Math.floor(Date.UTC(day.getFullYear(), day.getMonth(), day.getDate()) / 86400000);
  const seasonal = SEASONS.filter((s) => s.months.includes(day.getMonth() + 1)).flatMap((s) => s.keys);
  return { tip: TIPS[n % TIPS.length], season: seasonal.length ? seasonal[n % seasonal.length] : null };
}

/** Home: health tip of the day, plus one for the season, with read-aloud. */
export function HealthTip({ language }: { language: string }) {
  const t = ui(language);
  const [today] = useState(() => new Date());
  const { tip, season } = tipsFor(today);
  const tipText = t[tip] as string;
  const seasonText = season ? (t[season] as string) : '';
  const spoken = [tipText, seasonText].filter(Boolean).join('\n');

  return (
    <section className="card space-y-4 p-5" aria-labelledby="home-tip">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="home-tip" className="flex items-center gap-2 text-lg font-semibold text-ink"><Lightbulb size={20} className="text-brand" /> {t.tipTitle}</h2>
        <ReadAloudButton key={`${language}:${tip}:${season}`} text={spoken} lang={language} uiLang={language} className="btn-secondary btn-sm" />
      </div>
      <p className="text-base leading-relaxed text-ink">{tipText}</p>
      {season && (
        <div className="rounded-lg bg-brand-tint/60 p-4">
          <p className="text-sm font-semibold text-brand">{t.tipSeason}</p>
          <p className="mt-1 text-base leading-relaxed text-ink">{seasonText}</p>
        </div>
      )}
    </section>
  );
}
