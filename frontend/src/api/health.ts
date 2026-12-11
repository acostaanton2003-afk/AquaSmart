export async function checkHealth(signal: AbortSignal): Promise<void> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL
  if (!baseUrl) {
    throw new Error('Falta configurar VITE_API_BASE_URL')
  }

  const response = await fetch(`${baseUrl.replace(/\/$/, '')}/health`, { signal })
  if (!response.ok) {
    throw new Error('El backend no está disponible')
  }
  const body: unknown = await response.json()
  if (
    !body ||
    typeof body !== 'object' ||
    !('status' in body) ||
    body.status !== 'ok'
  ) {
    throw new Error('Respuesta de salud no válida')
  }
}
