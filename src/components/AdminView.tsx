import { useState } from 'react';
import { BarChart3, FlaskConical, ArrowLeft } from 'lucide-react';
import type { AiMode } from '../lib/api';
import { ModelInsights } from './ModelInsights';
import { LiveEvaluation } from './LiveEvaluation';
import { Logo } from './ui';
import { ui } from '../lib/i18n';

/**
 * Internal review page for project reviewers, reachable only at #/admin.
 * It is intentionally NOT linked from anywhere in the patient-facing product.
 * Labels come from the translation files (model and metric names stay in English).
 */
export function AdminView({ language, mode }: { language: string; mode: AiMode }) {
  const t = ui(language);
  const [tab, setTab] = useState<'metrics' | 'eval'>('metrics');
  const tabs = [
    { id: 'metrics' as const, label: t.adTabMetrics, icon: BarChart3 },
    { id: 'eval' as const, label: t.adTabEval, icon: FlaskConical },
  ];

  return (
    <div className="min-h-screen bg-page">
      <header className="sticky top-0 z-20 border-b border-line bg-white">
        <div className="container-content flex flex-wrap items-center justify-between gap-3 py-3">
          <div className="flex items-center gap-3">
            <Logo />
            <span className="chip-muted">{t.adInternal}</span>
          </div>
          <a href="#" className="btn-ghost text-sm"><ArrowLeft size={18} className="rtl:rotate-180" /> {t.adBack}</a>
        </div>
        <nav className="container-content flex gap-1" aria-label={t.adPagesAria}>
          {tabs.map((x) => (
            <button key={x.id} onClick={() => setTab(x.id)} aria-current={tab === x.id ? 'page' : undefined}
              className={`-mb-px flex min-h-[44px] items-center gap-2 border-b-2 px-3 text-[15px] font-medium ${tab === x.id ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink'}`}>
              <x.icon size={18} /> {x.label}
            </button>
          ))}
        </nav>
      </header>
      <main className="container-content py-8">
        {tab === 'metrics' ? <ModelInsights language={language} /> : <LiveEvaluation mode={mode} language={language} />}
      </main>
    </div>
  );
}
