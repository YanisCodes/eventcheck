import { useAuthStore } from '../store/authStore.js'
import { useServerStore } from '../store/serverStore.js'

export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

const SLOW_REQUEST_MS = 3000 // au-delà : on suppose un cold start Render
const TIMEOUT_MS = 60000

export class ApiError extends Error {
  constructor(status, message, code, data) {
    super(message)
    this.status = status
    this.code = code
    this.data = data
  }
}

function extractMessage(data, status) {
  if (data && typeof data.detail === 'string') return data.detail
  if (data && Array.isArray(data.detail) && data.detail[0]?.msg) return data.detail[0].msg
  if (status >= 500) return 'Le serveur a rencontré une erreur. Réessayez dans un instant.'
  return 'Une erreur est survenue.'
}

/**
 * Appel HTTP centralisé : jeton JWT, timeout, détection du cold start,
 * et normalisation de toutes les erreurs en ApiError (jamais d'écran blanc).
 */
export async function request(
  path,
  { method = 'GET', body, timeout = TIMEOUT_MS, responseType = 'json' } = {},
) {
  const { token, logout } = useAuthStore.getState()
  const server = useServerStore.getState()
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeout)
  let slowFlagged = false
  const slowId = setTimeout(() => {
    slowFlagged = true
    server.startSlow()
  }, SLOW_REQUEST_MS)

  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      signal: controller.signal,
      headers: {
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new ApiError(
        0,
        'Le serveur ne répond pas. Réessayez dans quelques secondes.',
        'TIMEOUT',
      )
    }
    throw new ApiError(0, 'Impossible de joindre le serveur. Vérifiez votre connexion.', 'NETWORK')
  } finally {
    clearTimeout(timeoutId)
    clearTimeout(slowId)
    if (slowFlagged) server.endSlow()
  }

  if (response.status === 204) return null
  if (response.ok && responseType === 'blob') {
    const disposition = response.headers.get('Content-Disposition') || ''
    const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? 'export'
    return { blob: await response.blob(), filename }
  }
  const data = await response.json().catch(() => null)

  if (!response.ok) {
    if (response.status === 401 && token) logout() // session expirée
    throw new ApiError(
      response.status,
      extractMessage(data, response.status),
      data?.code ?? `HTTP_${response.status}`,
      data,
    )
  }
  return data
}
