import { cleanup, render } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import { TankWater } from './TankWater'

afterEach(cleanup)

it('keeps measured mean height and independent clipping definitions for multiple tanks', () => {
  const { container } = render(<><TankWater level={35} /><TankWater level={65} /></>)
  const levels = container.querySelectorAll<SVGGElement>('.water-level')
  expect(levels[0].style.transform).toBe('translateY(65%)')
  expect(levels[1].style.transform).toBe('translateY(35%)')
  expect(container.querySelectorAll('.water-wave')).toHaveLength(4)
  const ids = [...container.querySelectorAll('clipPath')].map(item => item.id)
  expect(new Set(ids).size).toBe(2)
})

it('renders no water at zero or missing readings and flat full coverage at 100 percent', () => {
  const { container, rerender } = render(<TankWater level={0} />)
  expect(container.querySelector('.water-level')).toBeNull()
  rerender(<TankWater level={null} />)
  expect(container.querySelector('.water-level')).toBeNull()
  rerender(<TankWater level={100} />)
  expect(container.querySelector<SVGGElement>('.water-level')?.style.transform).toBe('translateY(0%)')
  expect(container.querySelector('path')?.getAttribute('d')).toContain('C -83.333 0 -66.667 0 -50 0')
  rerender(<TankWater level={120} />)
  expect(container.querySelector('svg')?.getAttribute('data-level')).toBe('100')
})
