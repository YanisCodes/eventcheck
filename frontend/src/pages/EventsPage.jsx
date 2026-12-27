import { useEffect, useState } from 'react'
import { api } from '../api/endpoints.js'
import EventCard from '../components/EventCard.jsx'
import { EmptyState, ErrorBox } from '../components/Feedback.jsx'
import { Skeleton } from '../components/Spinner.jsx'
import { useAsync } from '../hooks/useAsync.js'
import { useT } from '../i18n/index.js'

export default function EventsPage() {
  const t = useT()
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')

  // Anti-rebond : on interroge l'API 350 ms après la dernière frappe
  useEffect(() => {
    const id = setTimeout(() => setQuery(search.trim()), 350)
    return () => clearTimeout(id)
  }, [search])

  const {
    data: events,
    loading,
    error,
    reload,
  } = useAsync(() => api.listEvents({ q: query || undefined }), [query])

  return (
    <div className="space-y-6">
      <section className="rounded-3xl bg-gradient-to-br from-brand-600 to-indigo-800 px-6 py-8 text-white sm:px-10 sm:py-12">
        <h1 className="text-2xl font-extrabold sm:text-4xl">{t('events.heroTitle')}</h1>
        <p className="mt-2 max-w-xl text-sm text-brand-100 sm:text-base">{t('events.heroText')}</p>
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t('events.search')}
          className="mt-6 w-full max-w-lg rounded-xl border-0 bg-white px-4 py-3 text-slate-800 shadow-lg outline-none focus:ring-4 focus:ring-white/40"
          aria-label={t('events.search')}
        />
      </section>

      <ErrorBox error={error} onRetry={reload} />

      {loading && !events ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-48" />
          ))}
        </div>
      ) : events && events.length === 0 ? (
        <EmptyState icon="🔍" title={t('events.emptyTitle')}>
          {query ? t('events.emptyTryOther') : t('events.emptyComeBack')}
        </EmptyState>
      ) : (
        <div
          className={`grid gap-4 transition-opacity sm:grid-cols-2 lg:grid-cols-3 ${loading ? 'opacity-60' : ''}`}
        >
          {events?.map((event) => (
            <EventCard key={event.id} event={event} />
          ))}
        </div>
      )}
    </div>
  )
}
