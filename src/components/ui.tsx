import type { ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, CircleAlert, Globe, Info, Phone } from 'lucide-react';
import { ui, UI_LANGUAGES } from '../lib/i18n';
import type { RegionalLanguageCode } from '../types';

export function LanguageSelect({ value, onChange, label }: { value: RegionalLanguageCode; onChange: (l: RegionalLanguageCode) => void; label: string }) {
  return (
    <label className="flex min-h-[40px] items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 text-ink focus-within:border-brand">
      <Globe size={18} className="text-muted" />
      <span className="sr-only">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value as RegionalLanguageCode)} className="max-w-[8.5rem] cursor-pointer bg-transparent py-1.5 text-sm font-medium focus:outline-none">
        {UI_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
      </select>
    </label>
  );
}

/** Brand mark + wordmark. */
export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <span className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-brand text-white" aria-hidden>
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 5v14M5 12h14" />
        </svg>
      </span>
      {!compact && <span className="text-lg font-bold tracking-tight text-ink">SwasthyaSaaS</span>}
    </span>
  );
}

/** Page heading used by every app screen: 24px title, 16px supporting line. */
export function SectionTitle({ title, desc, right, icon }: { title: string; desc?: string; right?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div className="flex min-w-0 items-start gap-3">
        {icon && <span className="mt-0.5 flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-brand-tint text-brand">{icon}</span>}
        <div className="min-w-0">
          <h1 className="page-title">{title}</h1>
          {desc && <p className="mt-1 max-w-2xl text-base text-muted">{desc}</p>}
        </div>
      </div>
      {right}
    </div>
  );
}

export function StatusChip({ status, lang = 'en' }: { status: 'NORMAL' | 'NEEDS_ATTENTION' | 'CRITICAL'; lang?: string }) {
  const t = ui(lang);
  if (status === 'CRITICAL') return <span className="chip-crit"><AlertTriangle size={14} /> {t.statusFar}</span>;
  if (status === 'NEEDS_ATTENTION') return <span className="chip-attn"><CircleAlert size={14} /> {t.statusOutside}</span>;
  return <span className="chip-ok"><CheckCircle2 size={14} /> {t.statusNormal}</span>;
}

export function ErrorNote({ message, onRetry, retryLabel = 'Try again' }: { message: string; onRetry?: () => void; retryLabel?: string }) {
  return (
    <div role="alert" className="flex flex-wrap items-start gap-3 rounded-xl border border-crit/20 bg-crit-tint p-4 text-base text-ink">
      <AlertTriangle className="mt-0.5 flex-shrink-0 text-crit" />
      <span className="min-w-[12rem] flex-1">{message}</span>
      {onRetry && <button onClick={onRetry} className="btn-secondary btn-sm">{retryLabel}</button>}
    </div>
  );
}

/** Neutral information box (e.g. a short explanation above a list). */
export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-line bg-page p-4 text-sm text-muted">
      <Info className="mt-0.5 flex-shrink-0 text-brand" size={18} />
      <div>{children}</div>
    </div>
  );
}

export function Disclaimer({ lang }: { lang: string }) {
  return (
    <p className="flex items-start gap-2 text-sm text-muted">
      <Info className="mt-0.5 flex-shrink-0" size={16} />
      {ui(lang).disclaimer}
    </p>
  );
}

/** Tap-to-call buttons for 108 / 112. */
export function EmergencyCallButtons({ lang, size = 'md' }: { lang: string; size?: 'sm' | 'md' }) {
  const t = ui(lang);
  const sm = size === 'sm' ? 'btn-sm' : '';
  return (
    <div className="flex flex-wrap gap-2">
      <a href="tel:108" className={`btn-danger ${sm}`}><Phone size={18} /> {t.call108}</a>
      <a href="tel:112" className={`btn-secondary ${sm} border-crit/30 text-crit hover:bg-crit-tint`}><Phone size={18} /> {t.call112}</a>
    </div>
  );
}

export function EmergencyBanner({ text, lang = 'en' }: { text: string; lang?: string }) {
  return (
    <div role="alert" className="space-y-3 rounded-xl border border-crit/30 bg-crit-tint p-4">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 flex-shrink-0 text-crit" />
        <p className="font-semibold text-crit regional-text">{text}</p>
      </div>
      <EmergencyCallButtons lang={lang} size="sm" />
    </div>
  );
}

/** Minimal markdown: **bold**, line breaks and "• " bullets — enough for assistant replies. */
export function RichText({ text }: { text: string }) {
  const lines = text.split('\n');
  return (
    <div className="space-y-1 regional-text">
      {lines.map((line, i) => {
        if (!line.trim()) return <div key={i} className="h-1.5" />;
        const parts = line.split(/(\*\*[^*]+\*\*)/g).map((p, j) =>
          p.startsWith('**') && p.endsWith('**') ? <strong key={j} className="font-semibold text-ink">{p.slice(2, -2)}</strong> : <span key={j}>{p}</span>,
        );
        const bullet = /^\s*[•-]\s/.test(line);
        return (
          <p key={i} className={bullet ? 'ps-4 -indent-3' : ''}>
            {parts}
          </p>
        );
      })}
    </div>
  );
}

/** Small statistic tile — used on the internal review pages only. */
export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="surface-sunk p-4">
      <div className="label">{label}</div>
      <div className="mt-1 text-2xl font-bold text-ink tabular">{value}</div>
      {hint && <div className="mt-1 text-sm text-muted">{hint}</div>}
    </div>
  );
}
