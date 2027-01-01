import { errorMessage } from '../i18n/index.js'
import { formatTime } from './format.js'

/** Traduit la réponse (ou l'erreur) de POST /events/{id}/scan en écran de résultat. */
export function toScanResult(response, error, t) {
  if (response) {
    return {
      kind: 'ok',
      title: t('scan.ok'),
      name: response.holder_name,
      detail: response.category_label,
    }
  }
  const data = error?.data ?? {}
  switch (error?.code) {
    case 'ALREADY_USED':
      return {
        kind: 'error',
        title: data.used_at
          ? t('scan.alreadyUsed', { time: formatTime(data.used_at) })
          : error.message,
        name: data.holder_name,
        detail: t('scan.alreadyUsedDetail'),
      }
    case 'CANCELLED':
      return {
        kind: 'error',
        title: t('scan.cancelled'),
        name: data.holder_name,
        detail: t('scan.refused'),
      }
    case 'INVALID_SIGNATURE':
      return { kind: 'warn', title: t('scan.invalid'), detail: t('scan.invalidDetail') }
    case 'WRONG_EVENT':
      return { kind: 'warn', title: t('scan.wrongEvent'), detail: t('scan.wrongEventDetail') }
    case 'UNKNOWN_TICKET':
      return { kind: 'warn', title: t('scan.unknown'), detail: t('scan.unknownDetail') }
    default:
      return { kind: 'warn', title: t('scan.error'), detail: errorMessage(error) }
  }
}
