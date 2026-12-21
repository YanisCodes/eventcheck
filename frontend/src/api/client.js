const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

// Appel unique vers l'API : renvoie le JSON, ou lève une erreur avec status, code et requestId.
export async function apiFetch(path, { headers, ...options } = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...headers },
  });
  const data = response.status === 204 ? null : await response.json().catch(() => null);

  if (!response.ok) {
    const message = typeof data?.detail === 'string' ? data.detail : `Erreur ${response.status}`;
    const error = new Error(message);
    error.status = response.status;
    error.code = data?.code;
    error.requestId = response.headers.get('X-Request-ID');
    throw error;
  }
  return data;
}
