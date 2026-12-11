import { cleanup, render, screen, fireEvent, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { MapPanel } from './MapPanel'
import type { MapPoint } from '../api/monitoring'

vi.mock('./LeafletMap', () => ({ LeafletMap: ({ points }: { points: MapPoint[] }) => <div>{points.length} marcadores de prueba</div> }))
const points: MapPoint[] = [
  { id: 'tank', kind: 'tank', label: 'Tanque de prueba', latitude: 15.5, longitude: -88.03, status: 'normal', description: 'Sin alertas' },
  { id: 'sensor', kind: 'sensor', label: 'Sensor de prueba', latitude: 15.51, longitude: -88.031, status: 'critical', description: 'Nivel bajo sintético' },
]
beforeEach(() => vi.stubEnv('VITE_API_BASE_URL', 'http://127.0.0.1:8000'))
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.unstubAllEnvs() })
function response(data: unknown) { return { ok: true, headers: new Headers({ 'X-AquaSmart-Source': 'local' }), json: async () => data } }

it('loads the existing map endpoint, filters and selects a point', async () => {
  const request = vi.fn().mockResolvedValue(response(points))
  vi.stubGlobal('fetch', request)
  render(<MapPanel refreshKey={0} />)
  await screen.findByText('2 elementos visibles')
  expect(request).toHaveBeenCalledWith('http://127.0.0.1:8000/monitoring/map', expect.objectContaining({ signal: expect.any(AbortSignal) }))
  fireEvent.change(screen.getByRole('combobox', { name: 'Estado del elemento' }), { target: { value: 'critical' } })
  expect(screen.getByText('1 elementos visibles')).toBeTruthy()
  expect(screen.queryByRole('button', { name: /Tanque de prueba/ })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: /Sensor de prueba/ }))
  expect(screen.getByText(/Nivel bajo sintético/)).toBeTruthy()
  fireEvent.change(screen.getByRole('combobox', { name: 'Tipo de elemento' }), { target: { value: 'incident' } })
  expect(screen.getByText('No hay elementos para estos filtros.')).toBeTruthy()
})

it('keeps existing markers when a refresh fails', async () => {
  const request = vi.fn().mockResolvedValue(response(points))
  vi.stubGlobal('fetch', request)
  const view = render(<MapPanel refreshKey={0} />)
  await screen.findByText('2 elementos visibles')
  request.mockRejectedValueOnce(new Error('offline'))
  view.rerender(<MapPanel refreshKey={1} />)
  await screen.findByRole('alert')
  expect(screen.getByText('2 elementos visibles')).toBeTruthy()
})

it('refreshes marker states from the API', async () => {
  const request = vi.fn().mockResolvedValue(response(points))
  vi.stubGlobal('fetch', request)
  const view = render(<MapPanel refreshKey={0} />)
  await screen.findByText('2 elementos visibles')
  fireEvent.change(screen.getByRole('combobox', { name: 'Estado del elemento' }), { target: { value: 'critical' } })
  request.mockResolvedValue(response(points.map(point => ({ ...point, status: 'normal' }))))
  view.rerender(<MapPanel refreshKey={1} />)
  await waitFor(() => expect(screen.getByText('No hay elementos para estos filtros.')).toBeTruthy())
})
