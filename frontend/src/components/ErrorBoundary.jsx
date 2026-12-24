import { Component } from 'react'
import { translate } from '../i18n/index.js'
import { useLangStore } from '../store/langStore.js'

/** Filet de sécurité : une erreur de rendu affiche un message au lieu d'un écran blanc. */
export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    console.error('Erreur UI :', error, info)
  }

  render() {
    if (!this.state.error) return this.props.children
    const t = (key) => translate(useLangStore.getState().lang, key)
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <div className="card max-w-md p-8 text-center">
          <p className="text-4xl">😵</p>
          <h1 className="mt-3 text-lg font-bold">{t('boundary.title')}</h1>
          <p className="mt-2 text-sm text-slate-600">{t('boundary.text')}</p>
          <button className="btn-primary mt-5" onClick={() => window.location.assign('/')}>
            {t('boundary.home')}
          </button>
        </div>
      </div>
    )
  }
}
