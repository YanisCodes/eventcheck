import { Link } from 'react-router-dom'
import { useT } from '../i18n/index.js'
import { publicCategories } from '../utils/events.js'
import { formatDateTime, formatPrice } from '../utils/format.js'

export default function EventCard({ event }) {
  const t = useT()
  const cats = publicCategories(event)
  const remaining = cats.reduce((sum, c) => sum + c.remaining, 0)
  const minPrice = cats.length ? Math.min(...cats.map((c) => Number(c.price))) : 0

  return (
    <Link
      to={`/events/${event.id}`}
      className="card group flex flex-col p-5 transition hover:-translate-y-0.5 hover:shadow-md"
    >
      <div className="mb-3 flex flex-wrap items-center gap-2 text-xs font-semibold">
        <span className="rounded-full bg-brand-50 px-2.5 py-1 text-brand-700">
          {formatDateTime(event.starts_at)}
        </span>
        {event.is_outdoor && (
          <span className="rounded-full bg-sky-50 px-2.5 py-1 text-sky-700">
            {t('events.outdoor')}
          </span>
        )}
      </div>
      <h3 className="text-lg leading-snug font-bold text-slate-900 group-hover:text-brand-700">
        {event.title}
      </h3>
      <p className="mt-1 text-sm text-slate-500">📍 {event.location_name}</p>
      <p className="mt-1 text-xs text-slate-400">
        {t('events.by', { name: event.organizer.full_name })}
      </p>

      <div className="mt-auto flex items-center justify-between pt-4 text-sm">
        <span className="font-semibold text-slate-800">
          {minPrice === 0 ? t('common.free') : t('events.from', { price: formatPrice(minPrice) })}
        </span>
        {remaining === 0 ? (
          <span className="rounded-full bg-red-100 px-2.5 py-1 text-xs font-bold text-red-700">
            {t('events.full')}
          </span>
        ) : (
          <span
            className={`text-xs font-medium ${remaining <= 5 ? 'text-orange-600' : 'text-slate-500'}`}
          >
            {t(remaining === 1 ? 'events.remainingOne' : 'events.remainingMany', { n: remaining })}
          </span>
        )}
      </div>
    </Link>
  )
}
