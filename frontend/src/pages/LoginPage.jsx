import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/endpoints.js'
import { ErrorBox } from '../components/Feedback.jsx'
import Spinner from '../components/Spinner.jsx'
import { useT } from '../i18n/index.js'
import { useAuthStore } from '../store/authStore.js'
import { safeNext } from '../utils/validation.js'

const DEMO_PASSWORD = 'Demo1234!'
const DEMO_ACCOUNTS = [
  { key: 'login.demoOrganizer', email: 'orga@eventcheck.dz', id: 'organizer' },
  { key: 'login.demoStudent', email: 'participant@estin.dz', id: 'student' },
  { key: 'login.demoVisitor', email: 'visiteur@gmail.com', id: 'visitor' },
]

export default function LoginPage() {
  const t = useT()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const setSession = useAuthStore((s) => s.setSession)
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const session = await api.login(form.email.trim(), form.password)
      setSession(session)
      const home = session.user.role === 'ORGANIZER' ? '/organizer' : '/'
      navigate(safeNext(params.get('next'), home), { replace: true })
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <form onSubmit={submit} className="card space-y-4 p-6 sm:p-8" noValidate>
        <h1 className="text-2xl font-bold">{t('login.title')}</h1>
        <ErrorBox error={error} />
        <div>
          <label htmlFor="email" className="label">
            {t('login.email')}
          </label>
          <input
            id="email"
            type="email"
            dir="ltr"
            autoComplete="email"
            required
            className="input"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
        </div>
        <div>
          <label htmlFor="password" className="label">
            {t('login.password')}
          </label>
          <input
            id="password"
            type="password"
            dir="ltr"
            autoComplete="current-password"
            required
            className="input"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
        </div>
        <button
          className="btn-primary w-full"
          disabled={loading || !form.email || !form.password}
          data-testid="login-submit"
        >
          {loading && <Spinner className="h-4 w-4 text-white" />}
          {t('login.submit')}
        </button>
        <p className="text-center text-sm text-slate-500">
          {t('login.noAccount')}{' '}
          <Link to="/register" className="font-medium text-brand-600 hover:underline">
            {t('login.signup')}
          </Link>
        </p>
      </form>

      <div className="card mt-4 p-4 text-sm">
        <p className="font-semibold">{t('login.demo')}</p>
        <p className="text-xs text-slate-500">
          {t('login.demoPassword')}{' '}
          <code className="rounded bg-slate-100 px-1">{DEMO_PASSWORD}</code>
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          {DEMO_ACCOUNTS.map((a) => (
            <button
              key={a.email}
              type="button"
              className="btn-secondary px-3 py-1 text-xs"
              data-testid={`demo-${a.id}`}
              onClick={() => setForm({ email: a.email, password: DEMO_PASSWORD })}
            >
              {t(a.key)}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
