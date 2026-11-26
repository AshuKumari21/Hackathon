import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { LucideProvider } from 'lucide-react'
import '@fontsource/plus-jakarta-sans/400.css'
import '@fontsource/plus-jakarta-sans/500.css'
import '@fontsource/plus-jakarta-sans/600.css'
import '@fontsource/plus-jakarta-sans/700.css'
import '@fontsource/plus-jakarta-sans/800.css'
import '@fontsource/noto-sans-devanagari/400.css'
import '@fontsource/noto-sans-devanagari/500.css'
import '@fontsource/noto-sans-devanagari/600.css'
import '@fontsource/noto-sans-devanagari/700.css'
// Indian scripts + Urdu (each file only downloads when its script appears on screen).
import '@fontsource/noto-sans-bengali/400.css'
import '@fontsource/noto-sans-bengali/600.css'
import '@fontsource/noto-sans-tamil/400.css'
import '@fontsource/noto-sans-tamil/600.css'
import '@fontsource/noto-sans-telugu/400.css'
import '@fontsource/noto-sans-telugu/600.css'
import '@fontsource/noto-sans-gujarati/400.css'
import '@fontsource/noto-sans-gujarati/600.css'
import '@fontsource/noto-sans-kannada/400.css'
import '@fontsource/noto-sans-kannada/600.css'
import '@fontsource/noto-sans-malayalam/400.css'
import '@fontsource/noto-sans-malayalam/600.css'
import '@fontsource/noto-sans-gurmukhi/400.css'
import '@fontsource/noto-sans-gurmukhi/600.css'
import '@fontsource/noto-sans-oriya/400.css'
import '@fontsource/noto-sans-oriya/600.css'
import '@fontsource/noto-sans-arabic/400.css'
import '@fontsource/noto-sans-arabic/600.css'
import './index.css'
import App from './App.tsx'
import { isRtl, loadLocale, storedLanguage } from './lib/i18n'

// Load the remembered language before the first render, so the page never flashes in English.
const initial = storedLanguage()
document.documentElement.lang = initial
document.documentElement.dir = isRtl(initial) ? 'rtl' : 'ltr'

loadLocale(initial).finally(() => {
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      {/* One icon style across the app: 20px, stroke 1.75 */}
      <LucideProvider size={20} strokeWidth={1.75}>
        <App initialLanguage={initial} />
      </LucideProvider>
    </StrictMode>,
  )
})
