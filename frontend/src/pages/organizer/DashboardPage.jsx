import { Link } from 'react-router-dom'
import { api } from '../../api/endpoints.js'
import { EmptyState, ErrorBox } from '../../components/Feedback.jsx'
import { Skeleton } from '../../components/Spinner.jsx'
import { useAsync } from '../../hooks/useAsync.js'
import { useT } from '../../i18n/index.js'
import { formatDateTime, isPast } from '../../utils/format.js'

function Progress({ value, max, color = 'bg-brand-600' }) {
  const pct = max ? Math.round((value / max) * 100) : 0
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
      <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
    </div>
  )
}

export default function DashboardPage() {
  const t = useT()
  const { data, loading, error, reload } = useAsync(() => api.myEvents(), [])
  // À venir d'abord (le plus proche en premier), puis les événements passés
  const events = data && [
    ...data
      .filter((e) => !isPast(e.ends_at))
      .sort((a, b) => a.starts_at.localeCompare(b.starts_at)),
    ...data.filter((e) => isPast(e.ends_at)),
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">{t('dash.title')}</h1>
        <Link to="/organizer/events/new" className="btn-primary">
          {t('dash.create')}
        </Link>
      </div>

      <ErrorBox error={error} onRetry={reload} />

      {loading ? (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <Skeleton key={i} className="h-32" />
          ))}
        </div>
      ) : events?.length === 0 ? (
        <EmptyState icon="📣" title={t('dash.emptyTitle')}>
          {t('dash.emptyText')}
        </EmptyState>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {events?.map((e) => {
            const past = isPast(e.ends_at)
            return (
              <div key={e.id} className={`card p-5 ${past ? 'opacity-70' : ''}`}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-brand-700">
                      {formatDateTime(e.starts_at)}
                    </p>
                    <h2 className="truncate text-lg font-bold">{e.title}</h2>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      past
                        ? 'bg-slate-200 text-slate-600'
                        : e.is_published
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {past
                      ? t('dash.finished')
                      : e.is_published
                        ? t('dash.published')
                        : t('dash.draft')}
                  </span>
                </div>

                <div className="mt-4 space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-500">{t('dash.booked')}</span>
                    <span className="font-semibold" dir="ltr">
                      {e.total_sold} / {e.total_quota}
                    </span>
                  </div>
                  <Progress value={e.total_sold} max={e.total_quota} />
                  <div className="flex justify-between">
                    <span className="text-slate-500">{t('dash.scanned')}</span>
                    <span className="font-semibold" dir="ltr">
                      {e.total_scanned} / {e.total_sold}
                    </span>
                  </div>
                  <Progress value={e.total_scanned} max={e.total_sold} color="bg-emerald-500" />
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  {!past && (
                    <Link to={`/organizer/events/${e.id}/scan`} className="btn-primary px-3 py-1.5">
                      {t('dash.scan')}
                    </Link>
                  )}
                  <Link to={`/organizer/events/${e.id}`} className="btn-secondary px-3 py-1.5">
                    {t('dash.manage')}
                  </Link>
                  <Link to={`/events/${e.id}`} className="btn-secondary px-3 py-1.5">
                    {t('dash.view')}
                  </Link>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
