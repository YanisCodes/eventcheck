import { errorMessage, useT } from '../i18n/index.js'
import { useLangStore } from '../store/langStore.js'

export function ErrorBox({ error, onRetry, className = '' }) {
  const t = useT()
  const lang = useLangStore((s) => s.lang)
  if (!error) return null
  return (
    <div
      role="alert"
      className={`flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 sm:flex-row sm:items-center sm:justify-between ${className}`}
    >
      <span>⚠️ {errorMessage(error, lang)}</span>
      {onRetry && (
        <button className="btn-secondary shrink-0" onClick={onRetry}>
          {t('common.retry')}
        </button>
      )}
    </div>
  )
}

export function SuccessBox({ children }) {
  return (
    <div
      role="status"
      className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800"
    >
      {children}
    </div>
  )
}

export function EmptyState({ icon = '📭', title, children }) {
  return (
    <div className="card flex flex-col items-center gap-2 px-6 py-14 text-center">
      <p className="text-4xl">{icon}</p>
      <h3 className="font-semibold">{title}</h3>
      {children && <div className="text-sm text-slate-500">{children}</div>}
    </div>
  )
}

const STATUS_STYLES = {
  VALIDE: 'bg-emerald-100 text-emerald-800',
  UTILISE: 'bg-slate-200 text-slate-700',
  ANNULE: 'bg-red-100 text-red-700',
}

export function StatusBadge({ status }) {
  const t = useT()
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_STYLES[status]}`}>
      {t(`status.${status}`)}
    </span>
  )
}
