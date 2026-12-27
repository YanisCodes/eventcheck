import { Link, Navigate, Outlet, useLocation } from 'react-router-dom'
import { useT } from '../i18n/index.js'
import { useAuthStore } from '../store/authStore.js'
import { EmptyState } from './Feedback.jsx'

/** Garde de route côté client (le vrai contrôle d'accès est fait par le backend). */
export default function ProtectedRoute({ role }) {
  const t = useT()
  const user = useAuthStore((s) => s.user)
  const location = useLocation()

  if (!user) {
    return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />
  }
  if (role && user.role !== role) {
    return (
      <EmptyState icon="🔒" title={t('protected.title')}>
        {t(role === 'ORGANIZER' ? 'protected.organizers' : 'protected.participants')}{' '}
        <Link to="/" className="text-brand-600 underline">
          {t('common.backHome')}
        </Link>
      </EmptyState>
    )
  }
  return <Outlet />
}
