import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useT } from '../i18n/index.js'
import { useAuthStore } from '../store/authStore.js'

const linkClass = ({ isActive }) =>
  `rounded-lg px-3 py-2 text-sm font-medium transition ${
    isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-100'
  }`

export default function Navbar() {
  const t = useT()
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-3">
        <Link to="/" className="flex items-center gap-2 font-bold text-slate-900">
          <img src="/favicon.svg" alt="" className="h-8 w-8" />
          <span>EventCheck</span>
        </Link>

        <nav className="flex flex-wrap items-center gap-1">
          <NavLink to="/" end className={linkClass}>
            {t('nav.events')}
          </NavLink>
          {user?.role === 'PARTICIPANT' && (
            <NavLink to="/tickets" className={linkClass}>
              {t('nav.myTickets')}
            </NavLink>
          )}
          {user?.role === 'ORGANIZER' && (
            <NavLink to="/organizer" className={linkClass}>
              {t('nav.dashboard')}
            </NavLink>
          )}
          {user ? (
            <div className="flex items-center gap-2 sm:ms-1 sm:border-s sm:border-slate-200 sm:ps-3">
              <span className="hidden text-sm text-slate-600 sm:inline">{user.full_name}</span>
              <button onClick={handleLogout} className="btn-secondary px-3 py-1.5">
                {t('nav.logout')}
              </button>
            </div>
          ) : (
            <>
              <NavLink to="/login" className={linkClass}>
                {t('nav.login')}
              </NavLink>
              <Link to="/register" className="btn-primary px-3 py-1.5">
                {t('nav.register')}
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
