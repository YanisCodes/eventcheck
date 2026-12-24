import { translate } from '../i18n/index.js'
import { LANGS, useLangStore } from '../store/langStore.js'

const TZ = 'Africa/Algiers'

// Chiffres latins aussi en arabe (usage courant en Algérie)
const locale = () => `${LANGS[useLangStore.getState().lang].locale}-u-nu-latn`

const fmt = (iso, options) =>
  new Intl.DateTimeFormat(locale(), { timeZone: TZ, ...options }).format(new Date(iso))

export const formatDateTime = (iso) =>
  fmt(iso, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

export const formatDay = (iso) => fmt(iso, { weekday: 'long', day: 'numeric', month: 'long' })

export const formatTime = (iso) => fmt(iso, { hour: '2-digit', minute: '2-digit' })

export const formatPrice = (value) => {
  const lang = useLangStore.getState().lang
  const n = Number(value)
  if (n === 0) return translate(lang, 'common.free')
  return `${n.toLocaleString(locale())} ${translate(lang, 'common.currency')}`
}

/** ISO (UTC) -> valeur d'un <input type="datetime-local"> dans le fuseau du navigateur */
export const toInputValue = (iso) => {
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export const inputToIso = (value) => new Date(value).toISOString()

export const isPast = (iso) => new Date(iso).getTime() < Date.now()
