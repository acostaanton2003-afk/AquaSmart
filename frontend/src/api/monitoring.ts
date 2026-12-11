export interface Reading { id: string; sensor_id: string; value: number; measured_at: string; received_at: string; source: 'simulated' }
export interface Tank { id: string; sector_id: string; name: string; capacity_m3: number }
export interface Sensor {
  id: string; tank_id: string; name: string; measurement_kind: 'level' | 'flow';
  flow_role: 'inlet' | 'outlet' | null; status: 'enabled' | 'disabled'; unit: '%' | 'L/min'; latest_reading: Reading | null
}
export interface Alert { id: string; sensor_id: string; severity: 'critical' | 'warning'; message: string; closed_at: string | null; opened_at: string }
export interface Incident { id: string; tank_id: string | null; description: string; status: 'open' | 'in_progress' | 'resolved'; created_at: string }
export interface Overview {
  data_source: 'synthetic'
  summary: { residential: { id: string; name: string }; sectors: number; tanks: number; sensors: number;
    sensors_with_readings: number; open_incidents: number; active_alerts: number; latest_measured_at: string | null }
  sectors: { id: string; name: string }[]; tanks: Tank[]; sensors: Sensor[]; alerts: Alert[]; incidents: Incident[]
}
export interface History { data_source: 'synthetic'; sensor_id: string; unit: '%' | 'L/min'; items: Reading[]; has_more: boolean }

async function request(path: string, signal: AbortSignal): Promise<unknown> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL
  if (!baseUrl) throw new Error('Configura VITE_API_BASE_URL para conectar con FastAPI.')
  const response = await fetch(`${baseUrl.replace(/\/$/, '')}/monitoring/${path}`, { signal })
  if (!response.ok) throw new Error('FastAPI no está disponible o el modo local no está habilitado.')
  if (response.headers.get('X-AquaSmart-Source') !== 'local') throw new Error('Se requiere la fuente local explícita.')
  return response.json()
}

function isObject(value: unknown): value is Record<string, unknown> { return value !== null && typeof value === 'object' }

export async function fetchOverview(signal: AbortSignal): Promise<Overview> {
  const data = await request('overview', signal)
  if (!isObject(data) || data.data_source !== 'synthetic' || !isObject(data.summary)
      || !isObject(data.summary.residential) || typeof data.summary.residential.name !== 'string'
      || !['sectors', 'tanks', 'sensors', 'incidents', 'alerts'].every(key => Array.isArray(data[key]))
      || !['sectors', 'tanks', 'sensors', 'sensors_with_readings', 'open_incidents', 'active_alerts']
        .every(key => typeof (data.summary as Record<string, unknown>)[key] === 'number')) {
    throw new Error('FastAPI devolvió un resumen no válido.')
  }
  return data as unknown as Overview
}

export async function fetchHistory(sensorId: string, signal: AbortSignal): Promise<History> {
  const data = await request(`sensors/${encodeURIComponent(sensorId)}/readings?limit=200`, signal)
  if (!isObject(data) || data.sensor_id !== sensorId || data.data_source !== 'synthetic'
      || !Array.isArray(data.items) || !['%', 'L/min'].includes(String(data.unit))
      || !data.items.every((item: unknown) => isObject(item) && typeof item.value === 'number'
        && Number.isFinite(item.value) && typeof item.measured_at === 'string' && Number.isFinite(Date.parse(item.measured_at)))) {
    throw new Error('FastAPI devolvió un historial no válido.')
  }
  return data as unknown as History
}
