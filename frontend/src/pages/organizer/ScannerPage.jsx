import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api/endpoints.js'
import { ErrorBox } from '../../components/Feedback.jsx'
import Spinner, { PageLoader } from '../../components/Spinner.jsx'
import { useAsync } from '../../hooks/useAsync.js'
import { useT } from '../../i18n/index.js'
import { toScanResult } from '../../utils/scan.js'

const READER_ID = 'qr-reader'
const AUTO_DISMISS_MS = 3500

const THEMES = {
  ok: { bg: 'bg-emerald-600', icon: '✅' },
  error: { bg: 'bg-red-600', icon: '⛔' },
  warn: { bg: 'bg-orange-500', icon: '⚠️' },
}

export default function ScannerPage() {
  const t = useT()
  const { id } = useParams()
  const eventReq = useAsync(() => api.getEvent(id), [id])
  const [camera, setCamera] = useState('idle') // idle | starting | on | error
  const [cameraError, setCameraError] = useState(null)
  const [result, setResult] = useState(null)
  const [checking, setChecking] = useState(false)
  const [manualToken, setManualToken] = useState('')
  const [counts, setCounts] = useState({ ok: 0, refused: 0 })

  const scannerRef = useRef(null)
  const busyRef = useRef(false)
  const dismissRef = useRef(null)
  const handleTokenRef = useRef(null)

  const resume = () => {
    clearTimeout(dismissRef.current)
    setResult(null)
    busyRef.current = false
    try {
      if (scannerRef.current?.isScanning) scannerRef.current.resume()
    } catch {
      /* caméra déjà relancée */
    }
  }

  handleTokenRef.current = async (token) => {
    if (busyRef.current) return // ignore les lectures multiples du même QR
    busyRef.current = true
    try {
      if (scannerRef.current?.isScanning) scannerRef.current.pause(true)
    } catch {
      /* pause impossible : on continue */
    }
    setChecking(true)
    let outcome
    try {
      outcome = toScanResult(await api.scan(id, token.trim()), null, t)
    } catch (err) {
      outcome = toScanResult(null, err, t)
    } finally {
      setChecking(false)
    }
    setResult(outcome)
    setCounts((c) =>
      outcome.kind === 'ok' ? { ...c, ok: c.ok + 1 } : { ...c, refused: c.refused + 1 },
    )
    navigator.vibrate?.(outcome.kind === 'ok' ? 120 : [250, 100, 250])
    dismissRef.current = setTimeout(resume, AUTO_DISMISS_MS)
  }

  const stopCamera = async () => {
    const scanner = scannerRef.current
    scannerRef.current = null
    if (scanner) {
      try {
        if (scanner.isScanning) await scanner.stop()
        scanner.clear()
      } catch {
        /* déjà arrêtée */
      }
    }
    setCamera('idle')
  }

  const startCamera = async () => {
    setCamera('starting')
    setCameraError(null)
    try {
      // Import dynamique : la lib de scan n'alourdit que cette page
      const { Html5Qrcode } = await import('html5-qrcode')
      const scanner = new Html5Qrcode(READER_ID, { verbose: false })
      scannerRef.current = scanner
      await scanner.start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: 240, height: 240 } },
        (text) => handleTokenRef.current(text),
        () => {},
      )
      setCamera('on')
    } catch (err) {
      scannerRef.current = null
      setCamera('error')
      setCameraError(
        err?.name === 'NotAllowedError' || String(err).includes('Permission')
          ? t('scan.denied')
          : t('scan.noCamera'),
      )
    }
  }

  // Libère la caméra quand on quitte la page
  useEffect(
    () => () => {
      clearTimeout(dismissRef.current)
      const scanner = scannerRef.current
      if (scanner?.isScanning) scanner.stop().catch(() => {})
    },
    [],
  )

  const submitManual = (e) => {
    e.preventDefault()
    if (manualToken.trim()) {
      handleTokenRef.current(manualToken)
      setManualToken('')
    }
  }

  if (eventReq.loading) return <PageLoader label={t('common.loading')} />
  if (eventReq.error) return <ErrorBox error={eventReq.error} onRetry={eventReq.reload} />
  const theme = result ? THEMES[result.kind] : null

  return (
    <div className="mx-auto max-w-md space-y-4">
      <Link to={`/organizer/events/${id}`} className="text-sm text-brand-600 hover:underline">
        ← {eventReq.data.title}
      </Link>
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">{t('scan.title')}</h1>
        <div className="flex gap-2 text-xs font-semibold">
          <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-emerald-800">
            ✓ {counts.ok}
          </span>
          <span className="rounded-full bg-red-100 px-2.5 py-1 text-red-700">
            ✕ {counts.refused}
          </span>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div id={READER_ID} className="aspect-square w-full bg-slate-900" />
        <div className="flex gap-2 p-3">
          {camera === 'on' ? (
            <button className="btn-secondary w-full" onClick={stopCamera}>
              {t('scan.stop')}
            </button>
          ) : (
            <button
              className="btn-primary w-full"
              onClick={startCamera}
              disabled={camera === 'starting'}
            >
              {camera === 'starting' && <Spinner className="h-4 w-4 text-white" />}
              {t('scan.start')}
            </button>
          )}
        </div>
      </div>
      <ErrorBox error={cameraError} />

      <form onSubmit={submitManual} className="card space-y-2 p-4">
        <label htmlFor="manual" className="label">
          {t('scan.manual')}
        </label>
        <div className="flex gap-2">
          <input
            id="manual"
            className="input font-mono text-xs"
            placeholder="EC1.xxxxx.yyyyy"
            dir="ltr"
            value={manualToken}
            onChange={(e) => setManualToken(e.target.value)}
          />
          <button className="btn-primary" disabled={!manualToken.trim() || checking}>
            {t('scan.verify')}
          </button>
        </div>
      </form>

      {checking && !result && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/60">
          <Spinner className="h-12 w-12 text-white" />
        </div>
      )}

      {result && (
        <button
          type="button"
          onClick={resume}
          className={`fixed inset-0 z-50 flex flex-col items-center justify-center gap-3 p-8 text-center text-white ${theme.bg}`}
        >
          <span className="text-7xl">{theme.icon}</span>
          <span className="text-3xl font-extrabold">{result.title}</span>
          {result.name && <span className="text-2xl font-semibold">{result.name}</span>}
          {result.detail && <span className="text-lg opacity-90">{result.detail}</span>}
          <span className="mt-6 rounded-full bg-white/20 px-4 py-2 text-sm">{t('scan.next')}</span>
        </button>
      )}
    </div>
  )
}
