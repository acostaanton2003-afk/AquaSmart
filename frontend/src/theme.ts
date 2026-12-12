export type Theme = 'light' | 'dark'
export const themeStorageKey = 'aquasmart-theme'

export function readThemePreference(): Theme | null {
  try {
    const value = window.localStorage.getItem(themeStorageKey)
    return value === 'light' || value === 'dark' ? value : null
  } catch { return null }
}

export function systemTheme(): Theme {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme
  document.documentElement.style.colorScheme = theme
}

/** Runs before React mounts; does not persist an implicit operating-system choice. */
export function initializeTheme() {
  applyTheme(readThemePreference() ?? systemTheme())
}
