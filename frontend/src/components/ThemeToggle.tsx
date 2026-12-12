import type { Theme } from '../theme'
import { Icon } from './Icon'

export function ThemeToggle({ theme, onChange }: { theme: Theme; onChange: (theme: Theme) => void }) {
  const label = theme === 'dark' ? 'Activar tema claro' : 'Activar tema oscuro'
  return <button className="theme-toggle" type="button" aria-label={label} title={label}
    aria-pressed={theme === 'dark'} onClick={() => onChange(theme === 'dark' ? 'light' : 'dark')}>
    <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
  </button>
}
