import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/endpoints.js'
import { ErrorBox } from '../components/Feedback.jsx'
import Spinner from '../components/Spinner.jsx'
import { useT } from '../i18n/index.js'
import { useAuthStore } from '../store/authStore.js'
import { validateRegister } from '../utils/validation.js'

export default function RegisterPage() {
  const t = useT()
  const navigate = useNavigate()
  const setSession = useAuthStore((s) => s.setSession)
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'PARTICIPANT',
  })
  const [touched, setTouched] = useState(false)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const errors = validateRegister(form, t)

  const submit = async (e) => {
    e.preventDefault()
    setTouched(true)
    if (Object.keys(errors).length) return
    setLoading(true)
    setError(null)
    try {
      const session = await api.register({ ...form, email: form.email.trim() })
      setSession(session)
      navigate(session.user.role === 'ORGANIZER' ? '/organizer' : '/', { replace: true })
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  const field = (name, label, type = 'text', autoComplete) => (
    <div>
      <label htmlFor={name} className="label">
        {label}
      </label>
      <input
        id={name}
        type={type}
        dir={type === 'text' ? 'auto' : 'ltr'}
        autoComplete={autoComplete}
        className="input"
        value={form[name]}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })}
      />
      {touched && errors[name] && <p className="mt-1 text-xs text-red-600">{errors[name]}</p>}
    </div>
  )

  return (
    <form onSubmit={submit} className="card mx-auto max-w-md space-y-4 p-6 sm:p-8" noValidate>
      <h1 className="text-2xl font-bold">{t('register.title')}</h1>
      <ErrorBox error={error} />

      <fieldset>
        <legend className="label">{t('register.iam')}</legend>
        <div className="grid grid-cols-2 gap-2">
          {['PARTICIPANT', 'ORGANIZER'].map((value) => (
            <label
              key={value}
              className={`cursor-pointer rounded-lg border p-3 text-center text-sm font-medium ${
                form.role === value
                  ? 'border-brand-500 bg-brand-50 text-brand-700'
                  : 'border-slate-300'
              }`}
            >
              <input
                type="radio"
                name="role"
                value={value}
                className="sr-only"
                checked={form.role === value}
                onChange={() => setForm({ ...form, role: value })}
              />
              {t(value === 'ORGANIZER' ? 'register.organizer' : 'register.participant')}
            </label>
          ))}
        </div>
      </fieldset>

      {field(
        'full_name',
        t(form.role === 'ORGANIZER' ? 'register.clubName' : 'register.fullName'),
        'text',
        'name',
      )}
      {field('email', t('login.email'), 'email', 'email')}
      {form.role === 'PARTICIPANT' && (
        <p className="-mt-2 text-xs text-slate-500">{t('register.studentTip')}</p>
      )}
      {field('password', t('login.password'), 'password', 'new-password')}

      <button className="btn-primary w-full" disabled={loading}>
        {loading && <Spinner className="h-4 w-4 text-white" />}
        {t('register.submit')}
      </button>
      <p className="text-center text-sm text-slate-500">
        {t('register.already')}{' '}
        <Link to="/login" className="font-medium text-brand-600 hover:underline">
          {t('nav.login')}
        </Link>
      </p>
    </form>
  )
}
