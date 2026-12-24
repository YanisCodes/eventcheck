import { request } from './client.js'

const qs = (params) => {
  const entries = Object.entries(params).filter(
    ([, v]) => v !== undefined && v !== '' && v !== null,
  )
  return entries.length ? `?${new URLSearchParams(entries)}` : ''
}

export const api = {
  health: () => request('/health', { timeout: 90000 }),

  // Authentification
  login: (email, password) => request('/auth/login', { method: 'POST', body: { email, password } }),
  register: (payload) => request('/auth/register', { method: 'POST', body: payload }),
  me: () => request('/auth/me'),

  // Événements publics
  listEvents: (params = {}) => request(`/events${qs(params)}`),
  getEvent: (id) => request(`/events/${id}`),
  getWeather: (id) => request(`/events/${id}/weather`, { timeout: 15000 }),

  // Participant
  bookTicket: (eventId, categoryId) =>
    request(`/events/${eventId}/tickets`, { method: 'POST', body: { category_id: categoryId } }),
  myTickets: () => request('/tickets/me'),
  getTicket: (id) => request(`/tickets/${id}`),
  cancelTicket: (id) => request(`/tickets/${id}/cancel`, { method: 'POST' }),

  // Organisateur
  myEvents: () => request('/events/mine'),
  createEvent: (payload) => request('/events', { method: 'POST', body: payload }),
  updateEvent: (id, payload) => request(`/events/${id}`, { method: 'PATCH', body: payload }),
  deleteEvent: (id) => request(`/events/${id}`, { method: 'DELETE' }),
  attendees: (id) => request(`/events/${id}/attendees`),
  attendeesCsv: (id) => request(`/events/${id}/attendees.csv`, { responseType: 'blob' }),
  inviteStaff: (id, email) =>
    request(`/events/${id}/staff-tickets`, { method: 'POST', body: { email } }),
  scan: (id, token) => request(`/events/${id}/scan`, { method: 'POST', body: { token } }),
}
