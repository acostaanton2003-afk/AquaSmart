import type { ReactNode } from 'react'
import { Icon, type IconName } from './Icon'

/** Shared presentation only; module colors come from the enclosing section. */
export function ModuleHeading({ id, icon, eyebrow, title, description, children }: {
  id: string; icon: IconName; eyebrow: string; title: string; description: string; children?: ReactNode
}) {
  return <div className="panel-heading module-heading">
    <div className="module-heading-main"><span className="module-symbol"><Icon name={icon} /></span>
      <div className="module-heading-copy"><p className="eyebrow">{eyebrow}</p><h2 id={id}>{title}</h2>
        <p className="module-description">{description}</p></div>
    </div>
    {children && <div className="module-heading-controls">{children}</div>}
  </div>
}
