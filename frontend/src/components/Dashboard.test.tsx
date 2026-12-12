import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import { Dashboard } from './Dashboard'
import type { Overview } from '../api/monitoring'

afterEach(() => cleanup())

const measuredAt = '2026-12-10T18:00:25Z'
function overview(alerts: Overview['alerts']): Overview {
  return {
    data_source: 'synthetic',
    summary: { residential: { id: 'residential', name: 'Residencial de prueba' }, sectors: 1, tanks: 1,
      sensors: 1, sensors_with_readings: 0, open_incidents: 0, active_alerts: alerts.filter(a => a.closed_at === null).length, latest_measured_at: measuredAt },
    sectors: [{ id: 'sector', name: 'Sector de prueba' }],
    tanks: [{ id: 'tank', sector_id: 'sector', name: 'Tanque de prueba', capacity_m3: 50 }],
    sensors: [{ id: 'sensor', tank_id: 'tank', name: 'Nivel', measurement_kind: 'level', flow_role: null, status: 'enabled', unit: '%', latest_reading: null }],
    alerts, incidents: [],
  }
}

it('announces active alerts politely for screen readers', () => {
  const data = overview([{ id: 'alert', sensor_id: 'sensor', severity: 'critical', message: 'Alerta sintética de prueba', opened_at: measuredAt, closed_at: null }])
  render(<Dashboard data={data} refreshKey={0} />)
  expect(screen.getByRole('list').getAttribute('aria-live')).toBe('polite')
  expect(screen.getByText('Alerta sintética de prueba')).toBeTruthy()
})

it('does not render an alert list or aria-live region when there are no active alerts', () => {
  render(<Dashboard data={overview([])} refreshKey={0} />)
  expect(screen.getByText('No hay alertas activas.')).toBeTruthy()
  expect(screen.queryByRole('list')).toBeNull()
})
