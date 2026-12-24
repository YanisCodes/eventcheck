import { useCallback } from 'react'
import { useLangStore } from '../store/langStore.js'
import ar from './ar.js'
import fr from './fr.js'

const DICTIONARIES = { fr, ar }

export function translate(lang, key, vars = {}) {
  const text = DICTIONARIES[lang]?.[key] ?? fr[key] ?? key
  return text.replace(/\{(\w+)\}/g, (_, name) => (name in vars ? String(vars[name]) : `{${name}}`))
}

/** Hook de traduction : `const t = useT(); t('nav.events')`. Re-rend au changement de langue. */
export function useT() {
  const lang = useLangStore((s) => s.lang)
  return useCallback((key, vars) => translate(lang, key, vars), [lang])
}

/**
 * Message d'erreur affichable. En français on garde le message précis du serveur ;
 * en arabe on traduit à partir du `code` machine renvoyé par l'API.
 */
export function errorMessage(error, lang = useLangStore.getState().lang) {
  if (!error) return ''
  if (typeof error === 'string') return error
  if (lang !== 'fr' && error.code && ar[`error.${error.code}`]) {
    return translate(lang, `error.${error.code}`)
  }
  return error.message
}
