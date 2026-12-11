import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import App from './App'

afterEach(cleanup)

it.skipIf(import.meta.env.VITE_LIVE_TEST !== 'true')(
  'connects the rendered frontend to the running backend without mocking fetch',
  async () => {
    render(<App />)
    await waitFor(
      () => expect(screen.getByRole('status').textContent).toContain('Backend conectado'),
      { timeout: 6000 },
    )
  },
)
