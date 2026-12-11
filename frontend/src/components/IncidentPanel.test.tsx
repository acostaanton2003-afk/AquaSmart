import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { IncidentPanel } from './IncidentPanel'
import type { Overview } from '../api/monitoring'

vi.mock('./LeafletMap', () => ({ LeafletMap: ({ onPick }: { onPick: (lat: number, lng: number) => void }) => <button type="button" onClick={() => onPick(15.502, -88.032)}>Elegir ubicación ficticia</button> }))
const data = { sectors: [{ id: 'sector', name: 'Sector demo' }], tanks: [], incidents: [] } as unknown as Overview
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.unstubAllEnvs() })
it('does not promise recovery for an older backend without SQLite confirmation', () => {
  const props = { data, context: {}, selectedId: '', refreshKey: 0, onSelect: vi.fn(), onChange: vi.fn() }
  const view = render(<IncidentPanel {...props} />)
  expect(screen.getByText(/Este backend anterior no confirma persistencia/)).toBeTruthy()
  view.rerender(<IncidentPanel {...props} data={{ ...data, incident_storage: 'sqlite' }} />)
  expect(screen.getByText(/Reportes, fotos e historial confirmados se guardan en SQLite/)).toBeTruthy()
  expect(screen.getByText('Guardado local')).toBeTruthy()
})
function setup() {
  const request = vi.fn()
  vi.stubGlobal('fetch', request)
  vi.stubEnv('VITE_API_BASE_URL', 'http://127.0.0.1:8000')
  render(<IncidentPanel data={data} context={{}} selectedId="" refreshKey={0} onSelect={vi.fn()} onChange={vi.fn()} />)
  fireEvent.change(screen.getByLabelText('Título'), { target: { value: 'Reporte sintético' } })
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: 'Descripción ficticia de una revisión pendiente.' } })
  return request
}
it('requires a location, rejects oversized files and keeps the draft on API failure', async () => {
  const request = setup()
  fireEvent.click(screen.getByRole('button', { name: 'Crear reporte' }))
  expect(screen.getByRole('alert').textContent).toContain('Selecciona una ubicación')
  expect(request).not.toHaveBeenCalled()
  fireEvent.change(screen.getByLabelText(/Fotografía opcional/), { target: { files: [new File([new Uint8Array(2 * 1024 * 1024 + 1)], 'large.png', { type: 'image/png' })] } })
  expect(screen.getByRole('alert').textContent).toContain('hasta 2 MiB')
  fireEvent.click(screen.getByText('Elegir ubicación ficticia'))
  request.mockResolvedValue({ ok: false })
  fireEvent.click(screen.getByRole('button', { name: 'Crear reporte' }))
  await screen.findByText(/No se confirmó el reporte/)
  expect((screen.getByLabelText('Título') as HTMLInputElement).value).toBe('Reporte sintético')
})
it('previews, removes and replaces an optional photo without sending it before submit', async () => {
  const request = setup()
  const input = screen.getByLabelText(/Fotografía opcional/)
  fireEvent.change(input, { target: { files: [new File(['synthetic-preview'], 'demo.png', { type: 'image/png' })] } })
  await screen.findByAltText('Vista previa de la fotografía seleccionada')
  fireEvent.click(screen.getByRole('button', { name: 'Quitar fotografía' }))
  expect(screen.queryByAltText('Vista previa de la fotografía seleccionada')).toBeNull()
  fireEvent.change(input, { target: { files: [new File(['replacement'], 'replacement.jpg', { type: 'image/jpeg' })] } })
  await waitFor(() => expect(screen.getByAltText('Vista previa de la fotografía seleccionada').getAttribute('src')).toContain('data:image/jpeg'))
  expect(request).not.toHaveBeenCalled()
})
