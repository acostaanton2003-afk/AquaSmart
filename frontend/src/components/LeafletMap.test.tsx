import { cleanup, render, fireEvent, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { LeafletMap } from './LeafletMap'
import * as L from 'leaflet'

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

it('separates overlapping icons with leader lines and keeps source coordinates intact', () => {
  // jsdom has SVG DOM support but not the createSVGRect feature-detection method.
  const svg = L.Browser.svg
  Object.defineProperty(L.Browser, 'svg', { value: true, configurable: true })
  try {
    const points = ['one', 'two', 'three'].map(id => ({ id, kind: 'tank' as const, label: id,
      latitude: 15.5, longitude: -88.03, status: 'normal' as const, description: 'Demo' }))
    const original = structuredClone(points)
    const select = vi.fn()
    const view = render(<LeafletMap points={points} selectedKey="" onSelect={select} />)
    const icons = [...view.container.querySelectorAll<HTMLElement>('.demo-marker')]
    expect(icons).toHaveLength(3)
    expect(new Set(icons.map(icon => `${icon.style.marginLeft}:${icon.style.marginTop}`)).size).toBe(3)
    expect(view.container.querySelectorAll('path.leaflet-interactive')).toHaveLength(0)
    expect(view.container.querySelectorAll('.leaflet-overlay-pane path').length).toBeGreaterThan(0)
    fireEvent.click(icons[1])
    expect(select).toHaveBeenCalledWith('tank:two')
    expect(points).toEqual(original)
  } finally { cleanup(); Object.defineProperty(L.Browser, 'svg', { value: svg, configurable: true }) }
})
