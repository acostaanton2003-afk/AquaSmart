import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ThemeToggle } from './components/ThemeToggle'
import { initializeTheme, themeStorageKey } from './theme'
import { useTheme } from './useTheme'

function Harness() {
  const { theme, selectTheme } = useTheme()
  return <ThemeToggle theme={theme} onChange={selectTheme} />
}

function operatingSystem(dark: boolean) {
  const listeners = new Set<() => void>()
  const media = { matches: dark, addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener) }
  vi.stubGlobal('matchMedia', vi.fn(() => media))
  return { change(value: boolean) { act(() => { media.matches = value; listeners.forEach(listener => listener()) }) }, listeners }
}

beforeEach(() => { window.localStorage.clear(); delete document.documentElement.dataset.theme })
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); window.localStorage.clear(); delete document.documentElement.dataset.theme })

it('follows system changes until an explicit preference is selected, without storing the implicit choice', () => {
  const system = operatingSystem(true)
  const view = render(<Harness />)
  expect(document.documentElement.dataset.theme).toBe('dark')
  expect(window.localStorage.getItem(themeStorageKey)).toBeNull()
  system.change(false)
  expect(document.documentElement.dataset.theme).toBe('light')
  fireEvent.click(screen.getByRole('button', { name: 'Activar tema oscuro' }))
  expect(window.localStorage.getItem(themeStorageKey)).toBe('dark')
  system.change(true); system.change(false)
  expect(document.documentElement.dataset.theme).toBe('dark')
  view.unmount()
  expect(system.listeners.size).toBe(0)
})

it('restores the explicit preference after remount and exposes accessible state', () => {
  operatingSystem(true)
  window.localStorage.setItem(themeStorageKey, 'light')
  const view = render(<Harness />)
  const button = screen.getByRole('button', { name: 'Activar tema oscuro' })
  expect(button.getAttribute('aria-pressed')).toBe('false')
  fireEvent.click(button)
  expect(screen.getByRole('button', { name: 'Activar tema claro' }).getAttribute('aria-pressed')).toBe('true')
  view.unmount()
  render(<Harness />)
  expect(document.documentElement.dataset.theme).toBe('dark')
})

it('initializes before React mounts and ignores invalid stored values', () => {
  operatingSystem(true)
  window.localStorage.setItem(themeStorageKey, 'invalid')
  initializeTheme()
  expect(document.documentElement.dataset.theme).toBe('dark')
  expect(document.documentElement.style.colorScheme).toBe('dark')
})

it('keeps the current tab usable when localStorage is blocked', () => {
  operatingSystem(false)
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new DOMException('Blocked', 'SecurityError') })
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new DOMException('Blocked', 'SecurityError') })
  render(<Harness />)
  fireEvent.click(screen.getByRole('button', { name: 'Activar tema oscuro' }))
  expect(document.documentElement.dataset.theme).toBe('dark')
})
