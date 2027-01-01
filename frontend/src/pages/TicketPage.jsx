import { QRCodeSVG } from 'qrcode.react'
import { useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api } from '../api/endpoints.js'
import { EmptyState, ErrorBox, StatusBadge, SuccessBox } from '../components/Feedback.jsx'
import Spinner, { PageLoader } from '../components/Spinner.jsx'
import { useAsync } from '../hooks/useAsync.js'
import { useT } from '../i18n/index.js'
import { buildIcs, downloadFile } from '../utils/calendar.js'
import { formatDay, formatPrice, formatTime, isPast } from '../utils/format.js'

export default function TicketPage() {
  const t = useT()
  const { id } = useParams()
  const location = useLocation()
  const { data: ticket, loading, error, reload, setData } = useAsync(() => api.getTicket(id), [id])
  const [confirming, setConfirming] = useState(false)
  const [cancelling, setCancelling] = useState(false)
  const [actionError, setActionError] = useState(null)
  const [copied, setCopied] = useState(false)

  if (loading) return <PageLoader label={t('common.loading')} />
  if (error?.status === 404) return <EmptyState icon="🎟️" title={t('ticket.notFound')} />
  if (error) return <ErrorBox error={error} onRetry={reload} />

  const cancel = async () => {
    setCancelling(true)
    setActionError(null)
    try {
      setData(await api.cancelTicket(ticket.id))
      setConfirming(false)
    } catch (err) {
      setActionError(err)
    } finally {
      setCancelling(false)
    }
  }

  const copyToken = async () => {
    try {
      await navigator.clipboard.writeText(ticket.qr_token)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  const addToCalendar = () =>
    downloadFile(
      buildIcs(ticket, `${window.location.origin}/tickets/${ticket.id}`),
      `eventcheck-${ticket.event.id}.ics`,
      'text/calendar;charset=utf-8',
    )

  const canCancel = ticket.status === 'VALIDE' && !isPast(ticket.event.starts_at)

  return (
    <div className="mx-auto max-w-md space-y-4">
      <Link to="/tickets" className="text-sm text-brand-600 hover:underline">
        {t('ticket.back')}
      </Link>
      {location.state?.justBooked && ticket.status === 'VALIDE' && (
        <SuccessBox>{t('ticket.confirmed')}</SuccessBox>
      )}

      <div className="card overflow-hidden">
        <div className="bg-gradient-to-br from-brand-600 to-indigo-800 p-5 text-white">
          <p className="text-xs tracking-wider text-brand-100 uppercase">{ticket.category.label}</p>
          <h1 className="mt-1 text-xl font-bold">{ticket.event.title}</h1>
          <p className="mt-1 text-sm text-brand-100 first-letter:uppercase">
            {formatDay(ticket.event.starts_at)} · {formatTime(ticket.event.starts_at)}
          </p>
          <p className="text-sm text-brand-100">📍 {ticket.event.location_name}</p>
        </div>

        <div className="flex flex-col items-center gap-4 p-6">
          {ticket.status === 'VALIDE' && ticket.qr_token ? (
            <>
              <div className="rounded-2xl border-4 border-slate-900 bg-white p-3" data-testid="qr">
                <QRCodeSVG value={ticket.qr_token} size={232} level="M" marginSize={1} />
              </div>
              <p className="text-center text-xs text-slate-500">{t('ticket.brightness')}</p>
            </>
          ) : ticket.status === 'UTILISE' ? (
            <div className="py-8 text-center">
              <p className="text-5xl">✅</p>
              <p className="mt-2 font-semibold">{t('ticket.used')}</p>
              <p className="text-sm text-slate-500">
                {t('ticket.scannedAt', { time: formatTime(ticket.used_at) })}
              </p>
            </div>
          ) : (
            <div className="py-8 text-center">
              <p className="text-5xl">🚫</p>
              <p className="mt-2 font-semibold">{t('ticket.cancelled')}</p>
            </div>
          )}

          <dl className="grid w-full grid-cols-3 gap-2 border-t border-dashed border-slate-300 pt-4 text-center text-xs">
            <div>
              <dt className="text-slate-500">{t('ticket.holder')}</dt>
              <dd className="font-semibold">{ticket.holder_name}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{t('ticket.price')}</dt>
              <dd className="font-semibold">{formatPrice(ticket.price_paid)}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{t('ticket.status')}</dt>
              <dd className="mt-0.5">
                <StatusBadge status={ticket.status} />
              </dd>
            </div>
          </dl>
          <p className="font-mono text-[10px] text-slate-400" dir="ltr">
            {t('ticket.number', { code: ticket.code })}
          </p>
        </div>
      </div>

      <ErrorBox error={actionError} />
      {ticket.status === 'VALIDE' && (
        <div className="grid gap-2 sm:grid-cols-2">
          <button className="btn-secondary text-xs" onClick={addToCalendar}>
            {t('ticket.calendar')}
          </button>
          {ticket.qr_token && (
            <button className="btn-secondary text-xs" onClick={copyToken}>
              {copied ? t('ticket.copied') : t('ticket.copy')}
            </button>
          )}
        </div>
      )}
      {canCancel &&
        (confirming ? (
          <div className="card space-y-3 p-4 text-sm">
            <p>{t('ticket.cancelQuestion')}</p>
            <div className="flex gap-2">
              <button className="btn-danger flex-1" onClick={cancel} disabled={cancelling}>
                {cancelling && <Spinner className="h-4 w-4 text-white" />}
                {t('ticket.cancelYes')}
              </button>
              <button className="btn-secondary flex-1" onClick={() => setConfirming(false)}>
                {t('ticket.cancelNo')}
              </button>
            </div>
          </div>
        ) : (
          <button
            className="w-full text-sm text-red-600 hover:underline"
            onClick={() => setConfirming(true)}
          >
            {t('ticket.cancelLink')}
          </button>
        ))}
    </div>
  )
}
