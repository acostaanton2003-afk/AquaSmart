/** Presentation only: never use this rounded text in calculations or anomaly rules. */
const measurementFormatter = new Intl.NumberFormat('es-HN', { maximumFractionDigits: 1, useGrouping: false })

export function formatMeasurement(value: number): string {
  return measurementFormatter.format(Object.is(value, -0) ? 0 : value)
}
