import { useEffect, useRef } from 'react';
import { Siren, X, Phone, HeartHandshake, AlertTriangle } from 'lucide-react';
import type { RegionalLanguageCode } from '../types';
import { ui } from '../lib/i18n';

interface EmergencySOSModalProps {
  isOpen: boolean;
  onClose: () => void;
  language?: RegionalLanguageCode;
}

/**
 * Emergency help: real tap-to-call numbers and the warning signs that need care right away.
 * (Replaces an earlier simulated "broadcast" that did not actually contact anyone.)
 */
export function EmergencySOSModal({ isOpen, onClose, language = 'en' }: EmergencySOSModalProps) {
  const t = ui(language);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  // "{number}" is replaced by a tap-to-call link for Tele-MANAS.
  const [before, after = ''] = t.sosSelfHarm.split('{number}');

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink/40 p-0 sm:items-center sm:p-4" onClick={onClose}>
      <div
        role="dialog" aria-modal="true" aria-labelledby="sos-title"
        onClick={(e) => e.stopPropagation()}
        className="max-h-[92vh] w-full max-w-lg space-y-5 overflow-y-auto rounded-t-2xl border border-line bg-white p-6 shadow-raised sm:rounded-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-lg bg-crit-tint text-crit"><Siren /></span>
            <div className="min-w-0">
              <h2 id="sos-title" className="text-xl font-bold text-ink">{t.sosTitle}</h2>
              <p className="text-[15px] text-muted">{t.sosSub}</p>
            </div>
          </div>
          <button ref={closeRef} onClick={onClose} className="btn-ghost flex-shrink-0" aria-label={t.close}><X /></button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <a href="tel:108" className="btn-danger min-h-[56px] text-base"><Phone className="flex-shrink-0" /> {t.sos108}</a>
          <a href="tel:112" className="btn-secondary min-h-[56px] border-crit/30 text-base text-crit hover:bg-crit-tint"><Phone className="flex-shrink-0" /> {t.sos112}</a>
        </div>

        <div className="rounded-xl border border-crit/20 bg-crit-tint p-4">
          <h3 className="mb-2 flex items-center gap-2 text-base font-semibold text-crit"><AlertTriangle size={18} className="flex-shrink-0" /> {t.sosGetHelp}</h3>
          <ul className="space-y-1.5 text-[15px] text-ink">
            {t.sosSigns.map((s) => <li key={s} className="flex gap-2"><span className="mt-2 h-1.5 w-1.5 flex-shrink-0 rounded-full bg-crit" />{s}</li>)}
          </ul>
        </div>

        <div className="flex items-start gap-3 rounded-xl bg-page p-4 text-[15px] text-ink">
          <HeartHandshake className="mt-0.5 flex-shrink-0 text-brand" />
          <p>
            {before}
            <a href="tel:14416" className="font-semibold text-brand underline underline-offset-2">14416</a>
            {after}
          </p>
        </div>

        <p className="text-sm text-muted">{t.sosStay}</p>
      </div>
    </div>
  );
}
