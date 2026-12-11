import { cleanup, render, screen, waitFor, fireEvent } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import App from './App'

afterEach(cleanup)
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
