import { useT } from '../i18n/index.js'
import { useServerStore } from '../store/serverStore.js'
import Spinner from './Spinner.jsx'

/** Le backend gratuit Render s'endort après 15 min : on prévient l'utilisateur (~30 s). */
export default function ColdStartBanner() {
  const t = useT()
  const slow = useServerStore((s) => s.slowRequests > 0)
  if (!slow) return null
  return (
    <div
      role="status"
      className="flex items-center justify-center gap-3 bg-amber-100 px-4 py-2 text-center text-sm text-amber-900"
    >
      <Spinner className="h-4 w-4 text-amber-700" />
      <span>{t('cold.message')}</span>
    </div>
  )
}
