import { cleanup, render, screen, waitFor, fireEvent } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import App from './App'

beforeEach(() => vi.stubEnv('VITE_API_BASE_URL', 'http://127.0.0.1:8000'))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
})

it('renders AquaSmart and checks the backend health endpoint', async () => {
  const request = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ status: 'ok' }),
  })
  vi.stubGlobal('fetch', request)
  render(<App />)
  expect(screen.getByText('AquaSmart')).toBeTruthy()
  await waitFor(() =>
    expect(screen.getByRole('status').textContent).toContain('Backend conectado'),
  )
  expect(request).toHaveBeenCalledWith(
    'http://127.0.0.1:8000/health',
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})

it('shows a failure and allows retrying', async () => {
  const request = vi.fn()
    .mockRejectedValueOnce(new Error('offline'))
    .mockResolvedValue({ ok: true, json: async () => ({ status: 'ok' }) })
  vi.stubGlobal('fetch', request)
  render(<App />)
  await waitFor(() =>
    expect(screen.getByRole('status').textContent).toContain('Backend no disponible'),
  )
  fireEvent.click(screen.getByRole('button', { name: 'Comprobar conexión' }))
  await waitFor(() =>
    expect(screen.getByRole('status').textContent).toContain('Backend conectado'),
  )
})

it('rejects an invalid health response', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ status: 'failed' }),
  }))
  render(<App />)
  await waitFor(() =>
    expect(screen.getByRole('status').textContent).toContain('Backend no disponible'),
  )
})
