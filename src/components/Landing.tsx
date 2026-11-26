import { useState } from 'react';
import {
  ArrowRight, Stethoscope, FileText, FlaskConical, MessageCircle, Mic, BellRing, CheckCircle2,
  ShieldCheck, Siren, LockKeyhole, ChevronDown, Menu, X, Languages, AlertTriangle, Phone, Wifi, Pill,
} from 'lucide-react';
import type { NavTab, RegionalLanguageCode } from '../types';
import { ui } from '../lib/i18n';
import { EmergencyCallButtons, LanguageSelect, Logo } from './ui';

interface LandingProps {
  language: RegionalLanguageCode;
  onLanguage: (l: RegionalLanguageCode) => void;
  onOpenApp: (tab?: NavTab) => void;
}

/** Illustrative phone mockup of a symptom result. Purely decorative: example content, no numbers. */
function HeroMockup({ language }: { language: string }) {
  const t = ui(language);
  return (
    <div className="relative mx-auto w-full max-w-[360px]" aria-hidden>
      <div className="absolute -inset-x-6 -bottom-6 top-10 rounded-[2rem] bg-brand-tint" />
      <div className="relative rounded-[2rem] border border-line bg-white p-3 shadow-raised">
        <div className="mx-auto mb-3 h-1.5 w-16 rounded-full bg-line" />
        <div className="space-y-3 rounded-[1.4rem] bg-page p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Logo compact />
              <span className="text-sm font-semibold text-ink">{t.mockTitle}</span>
            </div>
            <span className="chip-muted text-xs">{t.mockExample}</span>
          </div>

          <div className="ms-8 rounded-2xl rounded-ee-md bg-brand px-3.5 py-2.5 text-sm text-white">
            <div className="mb-0.5 text-xs font-medium text-white/80">{t.mockYouSaid}</div>
            {t.mockSymptoms}
          </div>

          <div className="space-y-3 rounded-xl border border-line bg-white p-4">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wide text-muted">{t.mockMatch}</div>
              <div className="mt-0.5 text-lg font-bold text-ink">{t.mockCondition}</div>
              <div className="mt-1 flex items-center gap-1.5 text-sm text-muted"><Stethoscope size={16} className="text-brand" /> {t.mockDoctor}</div>
            </div>
            <ul className="space-y-1.5 border-t border-line pt-3 text-sm text-ink">
              <li className="flex items-start gap-2"><CheckCircle2 size={16} className="mt-0.5 flex-shrink-0 text-ok" /> {t.mockCare1}</li>
              <li className="flex items-start gap-2"><CheckCircle2 size={16} className="mt-0.5 flex-shrink-0 text-ok" /> {t.mockCare2}</li>
            </ul>
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-crit/25 bg-crit-tint p-3 text-sm text-crit">
            <AlertTriangle size={18} className="mt-0.5 flex-shrink-0" />
            <div className="space-y-2">
              <p className="font-medium">{t.mockWarn}</p>
              <span className="inline-flex items-center gap-1.5 rounded-md bg-crit px-2.5 py-1 text-xs font-semibold text-white"><Phone size={14} /> 108</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function SectionHeading({ title, sub, center = false }: { title: string; sub?: string; center?: boolean }) {
  return (
    <div className={center ? 'mx-auto max-w-2xl text-center' : 'max-w-2xl'}>
      <h2 className="text-[26px] font-bold text-ink sm:text-3xl">{title}</h2>
      {sub && <p className="mt-3 text-lg text-muted">{sub}</p>}
    </div>
  );
}

export function Landing({ language, onLanguage, onOpenApp }: LandingProps) {
  const t = ui(language);
  const [menuOpen, setMenuOpen] = useState(false);

  const links = [
    { href: '#features', label: t.navFeatures },
    { href: '#how-it-works', label: t.navHow },
    { href: '#languages', label: t.navLanguages },
    { href: '#safety', label: t.navSafety },
    { href: '#faq', label: t.navFaq },
  ];

  const features = [
    { icon: Stethoscope, title: t.f1Title, body: t.f1Body },
    { icon: FileText, title: t.f2Title, body: t.f2Body },
    { icon: FlaskConical, title: t.f3Title, body: t.f3Body },
    { icon: MessageCircle, title: t.f4Title, body: t.f4Body },
    { icon: Mic, title: t.f5Title, body: t.f5Body },
    { icon: BellRing, title: t.f6Title, body: t.f6Body },
    { icon: Pill, title: t.f7Title, body: t.f7Body },
  ];

  const steps = [
    { title: t.s1Title, body: t.s1Body },
    { title: t.s2Title, body: t.s2Body },
    { title: t.s3Title, body: t.s3Body },
  ];

  const safety = [
    { icon: Stethoscope, title: t.sf1Title, body: t.sf1Body, tone: 'brand' },
    { icon: Siren, title: t.sf2Title, body: t.sf2Body, tone: 'crit' },
    { icon: LockKeyhole, title: t.sf3Title, body: t.sf3Body, tone: 'brand' },
  ];

  const faqs = [
    [t.q1, t.a1], [t.q2, t.a2], [t.q3, t.a3], [t.q4, t.a4], [t.q5, t.a5], [t.q6, t.a6], [t.q7, t.a7],
  ];

  return (
    <div className="min-h-screen bg-white">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:start-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:shadow-raised">
        {t.skipToContent}
      </a>

      {/* 1. Top bar */}
      <header className="sticky top-0 z-30 border-b border-line bg-white/95 backdrop-blur-sm">
        <div className="container-content flex h-16 items-center justify-between gap-4">
          <a href="#top" className="rounded-lg" aria-label="SwasthyaSaaS"><Logo /></a>
          <nav className="hidden items-center gap-1 lg:flex" aria-label={t.ariaSections}>
            {links.map((l) => (
              <a key={l.href} href={l.href} className="rounded-lg px-3 py-2 text-[15px] font-medium text-muted transition-colors hover:bg-page hover:text-ink">{l.label}</a>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <div className="hidden sm:block"><LanguageSelect value={language} onChange={onLanguage} label={t.language} /></div>
            <button onClick={() => onOpenApp()} className="btn-primary hidden sm:inline-flex">{t.openApp}</button>
            <button onClick={() => setMenuOpen((o) => !o)} className="btn-ghost lg:hidden" aria-expanded={menuOpen} aria-controls="mobile-nav" aria-label={menuOpen ? t.closeMenu : t.openMenu}>
              {menuOpen ? <X /> : <Menu />}
            </button>
          </div>
        </div>
        {menuOpen && (
          <div id="mobile-nav" className="border-t border-line bg-white lg:hidden">
            <nav className="container-content flex flex-col py-3" aria-label={t.ariaSections}>
              {links.map((l) => (
                <a key={l.href} href={l.href} onClick={() => setMenuOpen(false)} className="rounded-lg px-3 py-3 text-base font-medium text-ink hover:bg-page">{l.label}</a>
              ))}
              <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-line px-3 pt-4 sm:hidden">
                <LanguageSelect value={language} onChange={onLanguage} label={t.language} />
                <button onClick={() => onOpenApp()} className="btn-primary flex-1">{t.openApp}</button>
              </div>
            </nav>
          </div>
        )}
      </header>

      <main id="main">
        {/* 2. Hero */}
        <section id="top" className="overflow-hidden bg-page">
          <div className="container-content grid items-center gap-12 py-14 sm:py-20 lg:grid-cols-[1.1fr_1fr] lg:gap-16 lg:py-24">
            <div className="space-y-7">
              <h1 className="text-4xl font-extrabold leading-[1.15] text-ink sm:text-5xl sm:leading-[1.1]">{t.heroTitle}</h1>
              <p className="max-w-xl text-lg text-muted sm:text-xl">{t.heroSub}</p>
              <div className="flex flex-col gap-3 sm:flex-row">
                <button onClick={() => onOpenApp('predictor')} className="btn-primary px-6 text-base">
                  <Stethoscope className="flex-shrink-0" /> {t.ctaSymptoms}
                </button>
                <button onClick={() => onOpenApp('scanner')} className="btn-secondary px-6 text-base">
                  <FileText /> {t.ctaUpload}
                </button>
              </div>
              <ul className="flex flex-col gap-2.5 text-[15px] text-muted sm:flex-row sm:flex-wrap sm:gap-x-6">
                {[t.heroPoint1, t.heroPoint2, t.heroPoint3].map((p) => (
                  <li key={p} className="flex items-center gap-2"><CheckCircle2 size={18} className="text-brand" /> {p}</li>
                ))}
              </ul>
            </div>
            <HeroMockup language={language} />
          </div>
        </section>

        {/* 3. Features */}
        <section id="features" className="bg-white py-16 sm:py-24">
          <div className="container-content space-y-12">
            <SectionHeading title={t.featuresTitle} sub={t.featuresSub} center />
            <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {features.map((f) => (
                <li key={f.title} className="card p-6">
                  <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-brand-tint text-brand"><f.icon /></span>
                  <h3 className="mt-5 text-lg font-semibold">{f.title}</h3>
                  <p className="mt-2 text-base text-muted">{f.body}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* 4. How it works */}
        <section id="how-it-works" className="border-y border-line bg-page py-16 sm:py-24">
          <div className="container-content space-y-12">
            <SectionHeading title={t.howTitle} sub={t.howSub} center />
            <ol className="grid gap-5 md:grid-cols-3">
              {steps.map((s, i) => (
                <li key={s.title} className="card relative p-6">
                  <span className="flex h-10 w-10 items-center justify-center rounded-full bg-brand text-base font-bold text-white">{i + 1}</span>
                  <h3 className="mt-5 text-lg font-semibold">{s.title}</h3>
                  <p className="mt-2 text-base text-muted">{s.body}</p>
                  {i < steps.length - 1 && (
                    <ArrowRight className="absolute -end-4 top-1/2 hidden -translate-y-1/2 rounded-full rtl:rotate-180 border border-line bg-white p-1 text-muted md:block" size={28} aria-hidden />
                  )}
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* 5. Languages */}
        <section id="languages" className="bg-white py-16 sm:py-24">
          <div className="container-content">
            <div className="mx-auto flex max-w-2xl flex-col items-center gap-5 text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-lg bg-brand-tint text-brand"><Languages /></span>
              <SectionHeading title={t.langTitle} sub={t.langSub} center />
              <p className="inline-flex items-center gap-2 rounded-full border border-line bg-page px-4 py-1.5 text-sm text-muted">
                <Wifi size={16} className="text-brand" /> {t.langNote}
              </p>
            </div>
          </div>
        </section>

        {/* 6. Safety & privacy */}
        <section id="safety" className="border-y border-line bg-page py-16 sm:py-24">
          <div className="container-content space-y-12">
            <div className="flex flex-col items-center gap-4 text-center">
              <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-brand-tint text-brand"><ShieldCheck /></span>
              <SectionHeading title={t.safetyTitle} sub={t.safetySub} center />
            </div>
            <ul className="grid gap-5 md:grid-cols-3">
              {safety.map((s) => (
                <li key={s.title} className={`card p-6 ${s.tone === 'crit' ? 'border-crit/25' : ''}`}>
                  <span className={`flex h-11 w-11 items-center justify-center rounded-lg ${s.tone === 'crit' ? 'bg-crit-tint text-crit' : 'bg-brand-tint text-brand'}`}><s.icon /></span>
                  <h3 className="mt-5 text-lg font-semibold">{s.title}</h3>
                  <p className="mt-2 text-base text-muted">{s.body}</p>
                </li>
              ))}
            </ul>
            <div className="card flex flex-col items-start gap-4 border-crit/25 p-5 sm:flex-row sm:items-center sm:justify-between">
              <p className="flex items-center gap-3 text-base font-semibold text-crit"><Siren className="flex-shrink-0" /> {t.footerEmergency}</p>
              <EmergencyCallButtons lang={language} />
            </div>
          </div>
        </section>

        {/* 7. FAQ */}
        <section id="faq" className="bg-white py-16 sm:py-24">
          <div className="container-content max-w-3xl space-y-10">
            <SectionHeading title={t.faqTitle} center />
            <div className="card divide-y divide-line">
              {faqs.map(([q, a]) => (
                <details key={q} className="group">
                  <summary className="flex min-h-[56px] cursor-pointer items-center justify-between gap-4 px-5 py-4 text-start text-base font-semibold text-ink hover:bg-page">
                    {q}
                    <ChevronDown className="flex-shrink-0 text-muted transition-transform group-open:rotate-180" />
                  </summary>
                  <p className="px-5 pb-5 text-base text-muted">{a}</p>
                </details>
              ))}
            </div>
          </div>
        </section>

        {/* 8. Closing call-to-action */}
        <section className="bg-white pb-16 sm:pb-24">
          <div className="container-content">
            <div className="flex flex-col items-start gap-6 rounded-2xl bg-brand px-6 py-10 sm:px-10 md:flex-row md:items-center md:justify-between">
              <div>
                <h2 className="text-2xl font-bold text-white sm:text-3xl">{t.ctaTitle}</h2>
                <p className="mt-2 text-lg text-white/85">{t.ctaSub}</p>
              </div>
              <div className="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
                <button onClick={() => onOpenApp('predictor')} className="btn bg-white px-6 text-base text-brand hover:bg-brand-tint">{t.ctaSymptoms}</button>
                <button onClick={() => onOpenApp('scanner')} className="btn border border-white/60 px-6 text-base text-white hover:bg-white/10">{t.ctaUpload}</button>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-line bg-page">
        <div className="container-content space-y-8 py-12">
          <div className="flex flex-col gap-6 md:flex-row md:items-start md:justify-between">
            <div className="space-y-2">
              <Logo />
              <p className="text-base text-muted">{t.footerTagline}</p>
            </div>
            <nav className="flex flex-wrap gap-x-6 gap-y-2" aria-label={t.ariaFooter}>
              {links.map((l) => <a key={l.href} href={l.href} className="text-[15px] text-muted hover:text-ink">{l.label}</a>)}
            </nav>
          </div>
          <div className="space-y-3 border-t border-line pt-6">
            <p className="max-w-3xl text-sm text-muted">{t.footerDisclaimer}</p>
            <p className="flex items-center gap-2 text-sm font-semibold text-crit"><Phone size={16} /> {t.footerEmergency}</p>
            <p className="text-sm text-muted">© {new Date().getFullYear()} SwasthyaSaaS</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
