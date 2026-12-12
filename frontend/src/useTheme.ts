import { useEffect, useLayoutEffect, useState } from 'react'
import { applyTheme, readThemePreference, systemTheme, themeStorageKey, type Theme } from './theme'

export function useTheme() {
  const [preference, setPreference] = useState<Theme | null>(readThemePreference)
  const [system, setSystem] = useState<Theme>(systemTheme)
  const theme = preference ?? system

  useLayoutEffect(() => { applyTheme(theme) }, [theme])
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const update = () => setSystem(media.matches ? 'dark' : 'light')
    update()
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])

  function selectTheme(next: Theme) {
    setPreference(next)
    try { window.localStorage.setItem(themeStorageKey, next) } catch { /* Current-tab choice still works if storage is blocked. */ }
  }

  return { theme, selectTheme }
}
