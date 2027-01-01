import { useEffect } from 'react'
import { Route, Routes } from 'react-router-dom'
import { api } from './api/endpoints.js'
import { useT } from './i18n/index.js'
import ColdStartBanner from './components/ColdStartBanner.jsx'
import Navbar from './components/Navbar.jsx'
import ProtectedRoute from './components/ProtectedRoute.jsx'
import EventDetailPage from './pages/EventDetailPage.jsx'
import EventsPage from './pages/EventsPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import MyTicketsPage from './pages/MyTicketsPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import ScannerPage from './pages/organizer/ScannerPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import TicketPage from './pages/TicketPage.jsx'

export default function App() {
  const t = useT()

  // Réveille le backend Render (cold start) dès l'arrivée sur le site
  useEffect(() => {
    api.health().catch(() => {})
  }, [])

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <ColdStartBanner />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:py-8">
        <Routes>
          <Route path="/" element={<EventsPage />} />
          <Route path="/events/:id" element={<EventDetailPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route element={<ProtectedRoute role="PARTICIPANT" />}>
            <Route path="/tickets" element={<MyTicketsPage />} />
            <Route path="/tickets/:id" element={<TicketPage />} />
          </Route>

          <Route element={<ProtectedRoute role="ORGANIZER" />}>
            <Route path="/organizer/events/:id/scan" element={<ScannerPage />} />
          </Route>

          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-500">
        {t('common.footer')}
      </footer>
    </div>
  )
}
