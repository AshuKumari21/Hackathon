import { useEffect, useState } from 'react';
import { BellRing, Menu, WifiOff, X } from 'lucide-react';
import { LanguageSelect } from './components/ui';
import { Sidebar } from './components/Sidebar';
import { Landing } from './components/Landing';
import { Overview } from './components/Overview';
import { HealthAssistant } from './components/HealthAssistant';
import { HealthCheckup } from './components/HealthCheckup';
import { MedicineSearch } from './components/MedicineSearch';
import { DocumentAnalyzer } from './components/DocumentAnalyzer';
import { DiseaseGuidance } from './components/DiseaseGuidance';
import { DoctorDirectory } from './components/DoctorDirectory';
import { RemindersTimeline } from './components/RemindersTimeline';
import { HealthRecords } from './components/HealthRecords';
import { EmergencySOSModal } from './components/EmergencySOSModal';
import { AdminView } from './components/AdminView';
import type { NavTab, RegionalLanguageCode } from './types';
import type { AiMode } from './lib/api';
import type { SavedMedicine } from './lib/storage';
import { useBackendStatus } from './lib/useBackend';
import { useReminderNotifier } from './lib/useReminderNotifier';
import { reminderDetail } from './lib/reminderText';
import { fmt, isRtl, loadLocale, rememberLanguage, ui } from './lib/i18n';

/** The app always routes automatically; the mode is no longer a user setting. */
const MODE: AiMode = 'auto';

const isAdminHash = () => window.location.hash.startsWith('#/admin');

export function App({ initialLanguage = 'en' }: { initialLanguage?: string }) {
  const [page, setPage] = useState<'landing' | 'workspace'>('landing');
  const [admin, setAdmin] = useState(isAdminHash);
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const [language, setLanguageState] = useState<RegionalLanguageCode>(initialLanguage as RegionalLanguageCode);
  /** Download the language file first, then switch — so no screen shows a half-translated state. */
  const setLanguage = (code: RegionalLanguageCode) => {
    loadLocale(code).then(() => setLanguageState(code));
  };
  const [menuOpen, setMenuOpen] = useState(false);
  const [sosOpen, setSosOpen] = useState(false);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);
  /** a prescription's medicines handed to Reminders ("Create reminders") */
  const [reminderMeds, setReminderMeds] = useState<SavedMedicine[] | null>(null);
  /** a specialist pre-selected on Find doctors ("Find a doctor" in check-up / chat results) */
  const [specialist, setSpecialist] = useState<string | null>(null);
  /** a saved record opened from Home ("Your latest results") */
  const [recordToOpen, setRecordToOpen] = useState<string | null>(null);
  const { connection, refresh } = useBackendStatus();
  const t = ui(language);
  // medicine reminders: checked while the app is open (browser notification + in-app message)
  const reminder = useReminderNotifier((name) => fmt(t.remDue, { name }), (r) => reminderDetail(r, language));
  const createReminders = (meds: SavedMedicine[]) => { setReminderMeds(meds); setActiveTab('reminders'); };
  const findDoctor = (key: string) => { setSpecialist(key); setActiveTab('doctors'); };
  const askAssistant = (text: string) => { setPendingPrompt(text); setActiveTab('chatbot'); };
  const openRecord = (id: string) => { setRecordToOpen(id); setActiveTab('memory'); };

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = isRtl(language) ? 'rtl' : 'ltr'; // Urdu mirrors the whole layout
    rememberLanguage(language);
  }, [language]);
  useEffect(() => {
    const onHash = () => setAdmin(isAdminHash());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);
  useEffect(() => { window.scrollTo({ top: 0 }); }, [activeTab, page]);

  // Hidden review route — not linked from anywhere in the product.
  if (admin) return <AdminView language={language} mode={MODE} />;

  const openApp = (tab: NavTab = 'dashboard') => { setActiveTab(tab); setPage('workspace'); };

  if (page === 'landing') {
    return <Landing language={language} onLanguage={setLanguage} onOpenApp={openApp} />;
  }

  const titles: Partial<Record<NavTab, string>> = {
    dashboard: t.home, chatbot: t.assistant, predictor: t.predictor, scanner: t.documents, medicines: t.medicines, guidance: t.diet,
    doctors: t.doctors, reminders: t.reminders, memory: t.memory,
  };

  return (
    <div className="flex min-h-screen bg-page">
      <Sidebar
        activeTab={activeTab} onSelectTab={setActiveTab} onOpenSos={() => setSosOpen(true)}
        language={language} onExit={() => setPage('landing')} open={menuOpen} onClose={() => setMenuOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 border-b border-line bg-white/95 backdrop-blur-sm">
          <div className="flex items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex min-w-0 items-center gap-2">
              <button onClick={() => setMenuOpen(true)} className="btn-ghost lg:hidden" aria-label={t.openMenu}><Menu /></button>
              <span className="min-w-0 text-base font-semibold leading-snug text-ink lg:hidden">{titles[activeTab]}</span>
            </div>
            <LanguageSelect value={language} onChange={setLanguage} label={t.language} />
          </div>
          {connection === 'offline' && (
            <div role="status" className="flex flex-wrap items-center gap-3 border-t border-attn/20 bg-attn-tint px-4 py-2.5 text-sm text-ink sm:px-6">
              <WifiOff size={18} className="flex-shrink-0 text-attn" />
              <span className="flex-1">{t.errNetwork}</span>
              <button onClick={refresh} className="btn-secondary btn-sm">{t.retry}</button>
            </div>
          )}
        </header>

        <main className="mx-auto w-full max-w-content flex-1 px-4 py-6 sm:px-6 sm:py-8">
          {activeTab === 'dashboard' && <Overview language={language} onNavigate={setActiveTab} onOpenSos={() => setSosOpen(true)} onAsk={askAssistant} onOpenRecord={openRecord} />}
          {activeTab === 'chatbot' && <HealthAssistant language={language} mode={MODE} initialPrompt={pendingPrompt} onConsumedPrompt={() => setPendingPrompt(null)} onFindDoctor={findDoctor} />}
          {activeTab === 'predictor' && <HealthCheckup language={language} onAskAssistant={askAssistant} onFindDoctor={findDoctor} />}
          {activeTab === 'scanner' && <DocumentAnalyzer language={language} mode={MODE} onCreateReminders={createReminders} />}
          {activeTab === 'medicines' && <MedicineSearch language={language} />}
          {activeTab === 'guidance' && <DiseaseGuidance language={language} />}
          {activeTab === 'doctors' && <DoctorDirectory language={language} specialist={specialist} />}
          {activeTab === 'reminders' && <RemindersTimeline language={language} fromPrescription={reminderMeds} onConsumed={() => setReminderMeds(null)} />}
          {activeTab === 'memory' && <HealthRecords language={language} onNavigate={setActiveTab} onCreateReminders={createReminders}
            openRecordId={recordToOpen} onOpenedRecord={() => setRecordToOpen(null)} />}
        </main>
      </div>

      {reminder.due && (
        <div role="alert" className="fixed inset-x-3 bottom-3 z-40 mx-auto flex max-w-md items-start gap-3 rounded-2xl border border-brand/30 bg-white p-4 shadow-raised">
          <BellRing className="mt-0.5 flex-shrink-0 text-brand" />
          <p dir="auto" className="flex-1 text-base font-medium text-ink">{reminder.due}</p>
          <button onClick={reminder.dismiss} className="text-muted hover:text-ink" aria-label={t.dismiss}><X size={18} /></button>
        </div>
      )}
      <EmergencySOSModal isOpen={sosOpen} onClose={() => setSosOpen(false)} language={language} />
    </div>
  );
}

export default App;
