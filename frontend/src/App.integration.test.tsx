import { cleanup, render, screen, waitFor, fireEvent } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import App from './App'

vi.mock('./components/LeafletMap', () => ({ LeafletMap: () => <div>Leaflet se verifica en su prueba independiente</div> }))
const live = import.meta.env.VITE_LIVE_TEST === 'true'
async function reset() {
  if (!live) return
  await fetch(`${import.meta.env.VITE_API_BASE_URL}/monitoring/simulation`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ action: 'reset' }),
  })
}
beforeEach(reset)
afterEach(async () => { cleanup(); await reset() })
it.skipIf(import.meta.env.VITE_LIVE_TEST !== 'true')(
  'renders the real FastAPI seed and changes history without mocking fetch',
  async () => {
    render(<App />)
    await screen.findByText('15%', {}, { timeout: 10000 })
    expect(screen.getAllByRole('meter')).toHaveLength(3)
    expect(screen.getByText('Residencial Demo Aqua')).toBeTruthy()
    await screen.findByText('6 muestras · %')
    fireEvent.change(screen.getByRole('combobox', { name: 'Sensor' }), {
      target: { value: '40000000-0000-4000-8000-000000000033' },
    })
    await screen.findByText('Este sensor no tiene muestras en la demostración.')
    fireEvent.click(screen.getByRole('button', { name: 'Actualizar' }))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Actualizar' }).hasAttribute('disabled')).toBe(false))
    expect(screen.getByText('15%')).toBeTruthy()
  }, 15000,
)

it.skipIf(!live)('runs real IoT scenarios, detects alerts, updates the map and resets', async () => {
  render(<App />)
  await screen.findByText('15%', {}, { timeout: 10000 })
  const scenario = await screen.findByRole('combobox', { name: 'Escenario IoT' })
  await waitFor(() => expect(screen.getByRole('button', { name: 'Iniciar simulación' }).hasAttribute('disabled')).toBe(false))
  fireEvent.change(scenario, { target: { value: 'low_level' } })
  fireEvent.click(screen.getByRole('button', { name: 'Iniciar simulación' }))
  await screen.findByText('12%', {}, { timeout: 5000 })
  await screen.findByText('Tanque · Alerta crítica', {}, { timeout: 5000 })
  fireEvent.change(scenario, { target: { value: 'leak' } })
  fireEvent.click(screen.getByRole('button', { name: 'Aplicar escenario' }))
  await screen.findByText(/Simulación: desequilibrio salida−entrada/, {}, { timeout: 10000 })
  await screen.findAllByText('Tanque · Advertencia')
  fireEvent.change(scenario, { target: { value: 'offline' } })
  fireEvent.click(screen.getByRole('button', { name: 'Aplicar escenario' }))
  await screen.findByText('Sin comunicación', {}, { timeout: 12000 })
  fireEvent.click(screen.getByRole('button', { name: 'Pausar simulación' }))
  await screen.findByText('Pausada')
  fireEvent.click(screen.getByRole('button', { name: 'Restablecer escenario' }))
  await screen.findByText('15%', {}, { timeout: 5000 })
}, 35000)
