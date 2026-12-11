import { expect, it } from 'vitest'
import { formatMeasurement } from './measurementFormat'

it('shows at most one decimal without changing source precision', () => {
  const source = { value: 65.123456 }
  expect(formatMeasurement(source.value)).toBe('65.1')
  expect(source.value).toBe(65.123456)
  expect(formatMeasurement(12.96)).toBe('13')
  expect(formatMeasurement(15)).toBe('15')
  expect(formatMeasurement(0)).toBe('0')
  expect(formatMeasurement(-0)).toBe('0')
})
