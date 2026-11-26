import { useEffect, useState } from 'react';
import { ExternalLink, Globe, MapPin, Phone, Siren, UserRound } from 'lucide-react';
import { api, type Specialist } from '../lib/api';
import { fmt, ui } from '../lib/i18n';
import { SectionTitle } from './ui';

const ESANJEEVANI = 'https://esanjeevani.mohfw.gov.in';

/**
 * Find a specialist near you: the user picks a type of specialist and we open a Google Maps "near me" search in a new
 * tab (nothing is sent to our server). Plus free government options. No made-up doctors, ratings or phone numbers.
 */
export function DoctorDirectory({ language, specialist }: { language: string; specialist?: string | null }) {
  const t = ui(language);
  const [list, setList] = useState<Specialist[]>([]);
  const [picked, setPicked] = useState<string | null>(specialist ?? null);

  useEffect(() => {
    let alive = true;
    api.specialists(language).then((r) => { if (alive) setList(r.specialists); }).catch(() => { /* list stays empty */ });
    return () => { alive = false; };
  }, [language]);

  const chosen = list.find((s) => s.key === (picked ?? specialist)) ?? null;

  return (
    <div className="space-y-6">
      <SectionTitle icon={<UserRound />} title={t.doctors} desc={t.fdDesc} />

      <section className="card mx-auto max-w-3xl space-y-4 p-4 sm:p-6">
        <h2 className="text-lg font-semibold text-ink">{t.fdChoose}</h2>
        <div className="grid grid-cols-1 gap-2 min-[400px]:grid-cols-2 sm:grid-cols-3">
          {list.map((s) => (
            <button key={s.key} onClick={() => setPicked(s.key)} aria-pressed={chosen?.key === s.key}
              className={`min-h-[52px] rounded-xl border px-3 py-2 text-start text-[15px] font-medium leading-snug transition-colors ${chosen?.key === s.key
                ? 'border-brand bg-brand text-white' : 'border-line bg-white text-ink hover:border-brand'}`}>
              {s.label}
            </button>
          ))}
        </div>
        {chosen && (
          <a href={chosen.maps_url} target="_blank" rel="noopener noreferrer"
            className="btn-primary flex min-h-[52px] w-full items-center justify-center gap-2 text-center text-base">
            <MapPin size={20} className="flex-shrink-0" />
            <span>{fmt(t.fdSearchMaps, { name: chosen.label })}</span>
            <ExternalLink size={16} className="flex-shrink-0" aria-label={t.fdOpensNewTab} />
          </a>
        )}
      </section>

      <section className="mx-auto max-w-3xl space-y-3">
        <h2 className="text-lg font-semibold text-ink">{t.fdFreeTitle}</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="card flex flex-col gap-3 p-4 sm:p-5">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand"><Phone /></span>
              <h3 className="text-base font-semibold text-ink">{t.fd104Title}</h3>
            </div>
            <p className="flex-1 text-[15px] text-muted">{t.fd104Body}</p>
            <a href="tel:104" className="btn-secondary min-h-[48px]"><Phone size={18} /> {t.fdCall104}</a>
          </div>
          <div className="card flex flex-col gap-3 p-4 sm:p-5">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand"><Globe /></span>
              <h3 className="text-base font-semibold text-ink">{t.fdEsanTitle}</h3>
            </div>
            <p className="flex-1 text-[15px] text-muted">{t.fdEsanBody}</p>
            <a href={ESANJEEVANI} target="_blank" rel="noopener noreferrer" className="btn-secondary min-h-[48px]">
              {t.fdEsanOpen} <ExternalLink size={16} aria-label={t.fdOpensNewTab} />
            </a>
          </div>
        </div>
        <p className="flex items-center gap-2 rounded-xl border border-crit/20 bg-crit-tint p-3 text-[15px] font-medium text-ink">
          <Siren size={18} className="flex-shrink-0 text-crit" /> {t.fdEmergency}
        </p>
      </section>
    </div>
  );
}
