import { useEffect, useState } from 'react'
import { fetchHistory, type History, type Sensor, type Tank } from '../api/monitoring'
import { formatMeasurement } from '../measurementFormat'
import { ModuleHeading } from './ModuleHeading'

export function measurementTime(value: string) {
  return new Intl.DateTimeFormat('es-HN', { hour: '2-digit', minute: '2-digit', second: '2-digit',
    hour12: false, timeZone: 'America/Tegucigalpa' }).format(new Date(value))
}

function Plot({ history }: { history: History }) {
  const [includeHistorical, setIncludeHistorical] = useState(false)
  const generated = history.items.filter(item => item.origin === 'simulation')
  const readings = [...(generated.length && !includeHistorical ? generated : history.items)].reverse()
  if (!readings.length) return <div className="empty chart-empty">Este sensor no tiene muestras en la demostración.</div>
  const maximum = history.unit === '%' ? 100 : Math.max(1, ...readings.map(item => item.value)) * 1.15
  const start = Date.parse(readings[0].measured_at)
  const duration = Math.max(1, Date.parse(readings[readings.length - 1].measured_at) - start)
  const points = readings.map(item => ({ x: 54 + (Date.parse(item.measured_at) - start) / duration * 630,
    y: 202 - item.value / maximum * 170, item }))
  const line = points.map(point => `${point.x},${point.y}`).join(' ')
  return <>
    {generated.length > 0 && <label className="chart-scope"><input type="checkbox" checked={includeHistorical}
      onChange={event => setIncludeHistorical(event.target.checked)} /> Incluir historial original de la semilla</label>}
    <div className="chart-legend"><span className="legend-dot" /> Medición simulada<span>{readings.length} muestras · {history.unit}</span></div>
    <svg className="history-chart" viewBox="0 0 720 250" role="img" aria-label={`Historial de mediciones en ${history.unit}`}>
      <defs><linearGradient id="water-fill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="var(--chart-line)" stopOpacity=".3" /><stop offset="100%" stopColor="var(--chart-line)" stopOpacity=".02" />
      </linearGradient></defs>
      {[0, 1, 2, 3, 4].map(index => {
        const y = 202 - index * 42.5
        return <g key={index}><line x1="54" x2="684" y1={y} y2={y} className="grid-line" />
          <text x="40" y={y + 4} textAnchor="end">{formatMeasurement(maximum * index / 4)}</text></g>
      })}
      <polygon points={`54,202 ${line} ${points[points.length - 1].x},202`} fill="url(#water-fill)" />
      <polyline points={line} fill="none" stroke="var(--chart-line)" strokeWidth="3" strokeLinejoin="round" />
      {points.map(({ x, y, item }) => <circle key={item.id} cx={x} cy={y} r="4" fill="var(--surface)" stroke="var(--chart-line)" strokeWidth="2">
        <title>{measurementTime(item.measured_at)}: {formatMeasurement(item.value)} {history.unit}</title></circle>)}
      <text x="54" y="231">{measurementTime(readings[0].measured_at)}</text>
      <text x="684" y="231" textAnchor="end">{measurementTime(readings[readings.length - 1].measured_at)}</text>
    </svg>
    <details className="chart-values"><summary>Ver valores de las muestras</summary>
      <table><thead><tr><th>Hora (Honduras)</th><th>Valor ({history.unit})</th></tr></thead>
        <tbody>{readings.map(item => <tr key={item.id}><td>{measurementTime(item.measured_at)}</td><td>{formatMeasurement(item.value)}</td></tr>)}</tbody></table>
    </details>
  </>
}

export function HistoryChart({ sensors, tanks, refreshKey }: { sensors: Sensor[]; tanks: Tank[]; refreshKey: number }) {
  const [selectedId, setSelectedId] = useState('')
  const sensorId = sensors.some(sensor => sensor.id === selectedId) ? selectedId : sensors[0]?.id ?? ''
  const [history, setHistory] = useState<History | null>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    setHistory(current => current?.sensor_id === sensorId ? current : null)
    setError(false)
    if (!sensorId) return
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 8000)
    let active = true
    fetchHistory(sensorId, controller.signal).then(data => { if (active) setHistory(data) })
      .catch(() => { if (active) setError(true) }).finally(() => window.clearTimeout(timeout))
    return () => { active = false; controller.abort(); window.clearTimeout(timeout) }
  }, [sensorId, refreshKey])
  return <section className="panel history-panel module-section module-history" aria-labelledby="history-title">
    <ModuleHeading id="history-title" icon="drop" eyebrow="COMPORTAMIENTO DEL AGUA" title="Historial de mediciones"
      description="Explora cómo cambian el nivel y el caudal con el tiempo.">
      {sensors.length > 0 && <label className="sensor-picker">Sensor<select value={sensorId} onChange={event => setSelectedId(event.target.value)}>
        {sensors.map(sensor => <option key={sensor.id} value={sensor.id}>
          {tanks.find(tank => tank.id === sensor.tank_id)?.name} · {sensor.name} ({sensor.unit})
        </option>)}
      </select></label>}
    </ModuleHeading>
    {!sensorId ? <p className="empty">No hay sensores disponibles.</p>
      : error ? <p role="alert" className="empty">No se pudo cargar el historial. Usa Actualizar para reintentar.</p>
        : !history ? <p role="status" className="empty chart-empty">Cargando historial…</p> : <Plot history={history} />}
    <p className="panel-note">Hora de Honduras (UTC−6). Datos sintéticos: semilla o simulación IoT local, nunca sensores físicos.</p>
  </section>
}
