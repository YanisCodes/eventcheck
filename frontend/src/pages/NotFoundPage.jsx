import { Link } from 'react-router-dom'
import { EmptyState } from '../components/Feedback.jsx'
import { useT } from '../i18n/index.js'

export default function NotFoundPage() {
  const t = useT()
  return (
    <EmptyState icon="🧭" title={t('notFound.title')}>
      <Link to="/" className="text-brand-600 underline">
        {t('common.backHome')}
      </Link>
    </EmptyState>
  )
}
