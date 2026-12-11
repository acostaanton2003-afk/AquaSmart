import { expect, it } from 'vitest'
import { layoutMarkers } from './mapMarkerLayout'

it('separates nearby icons deterministically without changing input locations', () => {
  const points = Array.from({ length: 25 }, (_, index) => ({ key: `point-${index}`, x: 100, y: 100 }))
  const original = structuredClone(points)
  const offsets = layoutMarkers(points)
  const values = [...offsets.values()]
  expect(points).toEqual(original)
  expect(layoutMarkers([...points].reverse())).toEqual(offsets)
  for (let i = 0; i < values.length; i++) for (let j = i + 1; j < values.length; j++) {
    expect(Math.hypot(values[i][0] - values[j][0], values[i][1] - values[j][1])).toBeGreaterThanOrEqual(32)
  }
})

it('leaves isolated icons on their original screen position', () => {
  expect([...layoutMarkers([{ key: 'a', x: 0, y: 0 }, { key: 'b', x: 100, y: 100 }]).values()]).toEqual([[0, 0], [0, 0]])
})
