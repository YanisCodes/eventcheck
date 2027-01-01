import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/endpoints.js'
import { EmptyState, ErrorBox } from '../components/Feedback.jsx'
import Spinner, { PageLoader } from '../components/Spinner.jsx'
import { useAsync } from '../hooks/useAsync.js'
import { useT } from '../i18n/index.js'
import { useAuthStore } from '../store/authStore.js'
import { formatDay, formatPrice, formatTime, isPast } from '../utils/format.js'

export default function EventDetailPage() {
  const t = useT()
  const { id } = useParams()
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)
  const { data: event, loading, error, reload } = useAsync(() => api.getEvent(id), [id])
  const [bookingId, setBookingId] = useState(null)
  const [bookingError, setBookingError] = useState(null)

  if (loading) return <PageLoader label={t('common.loading')} />
  if (error?.status === 404) return <EmptyState icon="🕵️" title={t('detail.notFound')} />
  if (error) return <ErrorBox error={error} onRetry={reload} />

  const started = isPast(event.starts_at)
  const isOwner = user?.role === 'ORGANIZER' && user.id === event.organizer.id

  const book = async (category) => {
    if (!user) {
      navigate(`/login?next=/events/${event.id}`)
      return
    }
    setBookingId(category.id)
    setBookingError(null)
    try {
      const ticket = await api.bookTicket(event.id, category.id)
      navigate(`/tickets/${ticket.id}`, { state: { justBooked: true } })
    } catch (err) {
      setBookingError(err)
      if (err.code === 'SOLD_OUT') reload() // rafraîchit les places restantes
    } finally {
      setBookingId(null)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <article className="space-y-5 lg:col-span-2">
        <Link to="/" className="text-sm text-brand-600 hover:underline">
          {t('detail.all')}
        </Link>
        <div className="card p-6">
          <div className="flex flex-wrap gap-2 text-xs font-semibold">
            {!event.is_published && (
              <span className="rounded-full bg-amber-100 px-2.5 py-1 text-amber-800">
                {t('detail.draft')}
              </span>
            )}
            {event.is_outdoor && (
              <span className="rounded-full bg-sky-50 px-2.5 py-1 text-sky-700">
                {t('events.outdoor')}
              </span>
            )}
          </div>
          <h1 className="mt-2 text-2xl font-extrabold text-slate-900 sm:text-3xl">{event.title}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {t('detail.organizedBy', { name: event.organizer.full_name })}
          </p>
          <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
            <div className="rounded-xl bg-slate-50 p-3">
              <dt className="text-xs font-semibold text-slate-500 uppercase">{t('detail.when')}</dt>
              <dd className="mt-0.5 font-medium first-letter:uppercase">
                {formatDay(event.starts_at)}
              </dd>
              <dd className="text-slate-600">
                {formatTime(event.starts_at)} – {formatTime(event.ends_at)}
              </dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <dt className="text-xs font-semibold text-slate-500 uppercase">
                {t('detail.where')}
              </dt>
              <dd className="mt-0.5 font-medium">{event.location_name}</dd>
              {event.latitude != null && (
                <a
                  className="text-brand-600 hover:underline"
                  href={`https://www.openstreetmap.org/?mlat=${event.latitude}&mlon=${event.longitude}#map=16/${event.latitude}/${event.longitude}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  {t('detail.map')}
                </a>
              )}
            </div>
          </dl>
          {event.description && (
            <p className="mt-5 leading-relaxed whitespace-pre-line text-slate-700">
              {event.description}
            </p>
          )}
        </div>
      </article>

      <aside className="space-y-4">
        <div className="card p-5">
          <h2 className="font-bold">{t('detail.tickets')}</h2>
          <ErrorBox error={bookingError} className="mt-3" />
          <ul className="mt-3 space-y-3">
            {event.categories.map((c) => {
              const soldOut = c.remaining === 0
              const staff = c.type === 'STAFF'
              return (
                <li key={c.id} className="rounded-xl border border-slate-200 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold">{c.label}</p>
                      <p className="text-xs text-slate-500">{t(`catHint.${c.type}`)}</p>
                    </div>
                    <p className="font-bold whitespace-nowrap text-brand-700">
                      {formatPrice(c.price)}
                    </p>
                  </div>
                  <div className="mt-3 flex items-center justify-between gap-3">
                    <span
                      className={`text-xs ${soldOut ? 'font-bold text-red-600' : 'text-slate-500'}`}
                    >
                      {soldOut
                        ? t('events.full')
                        : t('detail.places', { r: c.remaining, q: c.quota })}
                    </span>
                    {!staff && user?.role !== 'ORGANIZER' && (
                      <button
                        className="btn-primary px-3 py-1.5"
                        disabled={soldOut || started || bookingId !== null}
                        onClick={() => book(c)}
                        data-testid={`book-${c.type}`}
                      >
                        {bookingId === c.id && <Spinner className="h-4 w-4 text-white" />}
                        {started
                          ? t('detail.finished')
                          : soldOut
                            ? t('events.full')
                            : t('detail.book')}
                      </button>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
          {!user && (
            <p className="mt-3 text-xs">
              <Link to={`/login?next=/events/${event.id}`} className="text-brand-600 underline">
                {t('detail.loginToBook')}
              </Link>
            </p>
          )}
        </div>

        {isOwner && (
          <div className="card space-y-2 p-5">
            <h2 className="font-bold">{t('detail.organizerSpace')}</h2>
            <Link to={`/organizer/events/${event.id}/scan`} className="btn-primary w-full">
              {t('detail.scan')}
            </Link>
            <Link to={`/organizer/events/${event.id}`} className="btn-secondary w-full">
              {t('detail.manage')}
            </Link>
          </div>
        )}
      </aside>
    </div>
  )
}
