// Interface language (D33). The user-facing text lives in src/i18n/, one
// dictionary per language with the same shape; Spanish is the reference.
import { en } from '../i18n/en'
import { es } from '../i18n/es'

export type Lang = 'es' | 'en'
export const LANGS: Lang[] = ['es', 'en']

const MESSAGES = { es, en }
const LOCALES: Record<Lang, string> = { es: 'es-ES', en: 'en-GB' }
// Remembers this browser's choice (a convenience only).
const STORAGE_KEY = 'lang'

function isLang(value: string | null): value is Lang {
  return value === 'es' || value === 'en'
}

/** ?lang= in the URL (for shared links), then the stored choice, then the browser's language. */
function initialLang(): Lang {
  const fromUrl = new URLSearchParams(window.location.search).get('lang')
  if (isLang(fromUrl)) return fromUrl
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (isLang(stored)) return stored
  } catch {
    // Storage may be unavailable (private mode)
  }
  return navigator.language.toLowerCase().startsWith('es') ? 'es' : 'en'
}

class I18n {
  lang: Lang = $state(initialLang())

  /** Messages in the current language. */
  get t() {
    return MESSAGES[this.lang]
  }

  /** Locale for number formatting. */
  get locale() {
    return LOCALES[this.lang]
  }

  constructor() {
    this.applyToDocument()
  }

  set(lang: Lang) {
    this.lang = lang
    this.applyToDocument()
    try {
      localStorage.setItem(STORAGE_KEY, lang)
    } catch {
      // The choice just isn't remembered
    }
  }

  private applyToDocument() {
    document.documentElement.lang = this.lang
    document.title = this.t.title
  }
}

export const i18n = new I18n()

/** A number formatter for the current language (use inside $derived to follow changes). */
export function numberFormat(options?: Intl.NumberFormatOptions): Intl.NumberFormat {
  return new Intl.NumberFormat(i18n.locale, options)
}
