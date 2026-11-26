import { useEffect } from 'react';
import { Home, MessageCircle, Stethoscope, FileText, Pill, Salad, UserRound, BellRing, FolderHeart, Siren, ArrowLeft, X } from 'lucide-react';
import type { NavTab } from '../types';
import { ui } from '../lib/i18n';
import { Logo } from './ui';

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  onOpenSos: () => void;
  language: string;
  onExit: () => void;
  open: boolean;
  onClose: () => void;
}

export function Sidebar({ activeTab, onSelectTab, onOpenSos, language, onExit, open, onClose }: SidebarProps) {
  const t = ui(language);
  const groups: { title: string; items: { id: NavTab; label: string; icon: typeof Home }[] }[] = [
    { title: '', items: [{ id: 'dashboard', label: t.home, icon: Home }] },
    { title: t.groupTools, items: [
      { id: 'predictor', label: t.predictor, icon: Stethoscope },
      { id: 'scanner', label: t.documents, icon: FileText },
      { id: 'medicines', label: t.medicines, icon: Pill },
      { id: 'chatbot', label: t.assistant, icon: MessageCircle },
    ] },
    { title: t.groupCare, items: [
      { id: 'reminders', label: t.reminders, icon: BellRing },
      { id: 'memory', label: t.memory, icon: FolderHeart },
      { id: 'guidance', label: t.diet, icon: Salad },
      { id: 'doctors', label: t.doctors, icon: UserRound },
    ] },
  ];

  // Close the mobile drawer with Escape.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-ink/30 lg:hidden" onClick={onClose} aria-hidden />}
      <aside
        className={`fixed inset-y-0 start-0 z-40 flex w-72 flex-col border-e border-line bg-white transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:w-64 lg:translate-x-0 lg:rtl:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full rtl:translate-x-full'}`}
        aria-label={t.home}
      >
        <div className="flex items-center justify-between px-5 pb-5 pt-5">
          <button onClick={() => { onSelectTab('dashboard'); onClose(); }} className="rounded-lg" aria-label={t.ariaHome}><Logo /></button>
          <button onClick={onClose} className="btn-ghost lg:hidden" aria-label={t.closeMenu}><X /></button>
        </div>

        <nav className="flex-1 space-y-6 overflow-y-auto px-3 pb-4" aria-label={t.ariaMain}>
          {groups.map((g, gi) => (
            <div key={gi}>
              {g.title && <div className="px-3 pb-2 text-xs font-semibold uppercase tracking-wide text-muted">{g.title}</div>}
              <ul className="space-y-1">
                {g.items.map((it) => {
                  const active = activeTab === it.id;
                  return (
                    <li key={it.id}>
                      <button
                        onClick={() => { onSelectTab(it.id); onClose(); }}
                        aria-current={active ? 'page' : undefined}
                        className={`flex min-h-[44px] w-full items-center gap-3 rounded-lg px-3 text-start text-[15px] transition-colors ${active ? 'bg-brand-tint font-semibold text-brand' : 'text-ink hover:bg-page'}`}
                      >
                        <it.icon className={active ? 'text-brand' : 'text-muted'} />
                        {it.label}
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="space-y-2 border-t border-line p-4">
          <button onClick={() => { onOpenSos(); onClose(); }} className="btn-danger w-full"><Siren /> {t.sos}</button>
          <button onClick={onExit} className="btn-ghost w-full justify-start px-3 text-sm"><ArrowLeft size={18} className="rtl:rotate-180" /> {t.backToSite}</button>
        </div>
      </aside>
    </>
  );
}
