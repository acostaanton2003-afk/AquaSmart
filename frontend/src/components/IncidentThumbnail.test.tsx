import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { IncidentThumbnail } from './IncidentThumbnail'

afterEach(() => { cleanup(); vi.unstubAllEnvs() })
it('does not request an image when there is no evidence', () => {
  render(<IncidentThumbnail id="demo" hasPhoto={false} />)
  expect(screen.getByText('Sin fotografía')).toBeTruthy()
  expect(screen.queryByRole('img')).toBeNull()
})
it('loads lazily, retains its image across polling and opens the detail', () => {
  vi.stubEnv('VITE_API_BASE_URL', 'http://127.0.0.1:8000')
  const open = vi.fn()
  const view = render(<IncidentThumbnail id="demo" hasPhoto onOpen={open} />)
  const image = screen.getByRole('img')
  expect(image.getAttribute('loading')).toBe('lazy')
  view.rerender(<IncidentThumbnail id="demo" hasPhoto onOpen={open} />)
  expect(screen.getByRole('img')).toBe(image)
  fireEvent.click(screen.getByRole('button'))
  expect(open).toHaveBeenCalledOnce()
  fireEvent.error(image)
  expect(screen.getByText('Foto no disponible')).toBeTruthy()
  expect(screen.queryByRole('img')).toBeNull()
})
