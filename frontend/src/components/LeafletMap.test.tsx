import { cleanup, render, fireEvent, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { LeafletMap } from './LeafletMap'

afterEach(cleanup)
it('renders real Leaflet markers and attribution and survives tile errors', async () => {
  const select = vi.fn()
  const point = { id: 'one', kind: 'tank' as const, label: '<img src=x>', latitude: 15.5, longitude: -88.03,
    status: 'critical' as const, description: 'Ubicación demostrativa' }
  const view = render(<LeafletMap points={[point]} selectedKey="" onSelect={select} />)
  expect(view.container.querySelector('.marker-critical')).toBeTruthy()
  expect(screen.getAllByText('OpenStreetMap contributors').length).toBeGreaterThan(0)
  const tile = view.container.querySelector('.leaflet-tile')
  expect(tile).toBeTruthy()
  fireEvent.error(tile!)
  await screen.findByText(/Fondo cartográfico no disponible/)
  fireEvent.click(view.container.querySelector('.demo-marker')!)
  expect(select).toHaveBeenCalledWith('tank:one')
  expect(view.container.querySelector('.leaflet-popup-content img')).toBeNull()
  expect(view.container.querySelector('.leaflet-popup-content')?.textContent).toContain('<img src=x>')
})
