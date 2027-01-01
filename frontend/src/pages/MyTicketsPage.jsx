import { Link } from 'react-router-dom'
import { api } from '../api/endpoints.js'
import { EmptyState, ErrorBox, StatusBadge } from '../components/Feedback.jsx'
import { Skeleton } from '../components/Spinner.jsx'
import { useAsync } from '../hooks/useAsync.js'
import { useT } from '../i18n/index.js'
import { formatDateTime, isPast } from '../utils/format.js'

function TicketRow({ ticket }) {
  return (
    <Link
      to={`/tickets/${ticket.id}`}
      className="card flex items-center justify-between gap-4 p-4 transition hover:shadow-md"
    >
      <div className="min-w-0">
        <p className="truncate font-semibold text-slate-900">{ticket.event.title}</p>
        <p className="text-sm text-slate-500">
          {formatDateTime(ticket.event.starts_at)} · {ticket.category.label}
        </p>
      </div>
      <StatusBadge status={ticket.status} />
    </Link>
  )
}

export default function MyTicketsPage() {
  const t = useT()
  const { data: tickets, loading, error, reload } = useAsync(() => api.myTickets(), [])

  if (loading)
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-20" />
        ))}
      </div>
    )
  if (error) return <ErrorBox error={error} onRetry={reload} />

  const upcoming = tickets.filter((tk) => !isPast(tk.event.ends_at))
  const past = tickets.filter((tk) => isPast(tk.event.ends_at))

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">{t('tickets.title')}</h1>
      {tickets.length === 0 ? (
        <EmptyState icon="🎟️" title={t('tickets.emptyTitle')}>
          <Link to="/" className="text-brand-600 underline">
            {t('tickets.discover')}
          </Link>
        </EmptyState>
      ) : (
        <>
          <section className="space-y-3">
            <h2 className="text-sm font-semibold text-slate-500 uppercase">
              {t('tickets.upcoming')}
            </h2>
            {upcoming.length ? (
              upcoming.map((tk) => <TicketRow key={tk.id} ticket={tk} />)
            ) : (
              <p className="text-sm text-slate-500">{t('tickets.noneUpcoming')}</p>
            )}
          </section>
          {past.length > 0 && (
            <section className="space-y-3">
              <h2 className="text-sm font-semibold text-slate-500 uppercase">
                {t('tickets.past')}
              </h2>
              {past.map((tk) => (
                <TicketRow key={tk.id} ticket={tk} />
              ))}
            </section>
          )}
        </>
      )}
    </div>
  )
}
