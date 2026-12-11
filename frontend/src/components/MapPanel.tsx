import { useEffect, useState } from 'react'
import { fetchMap, type MapPoint } from '../api/monitoring'
import { LeafletMap } from './LeafletMap'
import { ModuleHeading } from './ModuleHeading'

const kindNames = { residential: 'Residencial', sector: 'Sector', tank: 'Tanque', sensor: 'Sensor', incident: 'Incidente' }
const stateNames = { normal: 'Normal', warning: 'Advertencia', critical: 'Alerta crítica' }

export function MapPanel({ refreshKey, onReportLocation }: { refreshKey: number; onReportLocation?: (point: MapPoint) => void }) {
  const [points, setPoints] = useState<MapPoint[] | null>(null)
  const [error, setError] = useState(false)
  const [kind, setKind] = useState('all')
  const [state, setState] = useState('all')
  const [selectedKey, setSelectedKey] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const timeout = window.setTimeout(() => controller.abort(), 8000)
    setError(false)
    fetchMap(controller.signal).then(result => { if (active) setPoints(result) })
      .catch(() => { if (active) setError(true) }).finally(() => window.clearTimeout(timeout))
    return () => { active = false; controller.abort(); window.clearTimeout(timeout) }
  }, [refreshKey])
  const visible = (points ?? []).filter(point => (kind === 'all' || point.kind === kind) && (state === 'all' || point.status === state))
  const selected = visible.find(point => `${point.kind}:${point.id}` === selectedKey)
  return <section id="map" className="panel map-panel module-section module-map" aria-labelledby="map-title">
    <ModuleHeading id="map-title" icon="map" eyebrow="UBICACIONES DEMOSTRATIVAS · SAN PEDRO SULA" title="Mapa de monitoreo"
      description="Localiza tanques, sensores e incidentes en el entorno demostrativo.">
      <div className="map-filters"><label>Tipo de elemento<select value={kind} onChange={event => setKind(event.target.value)}>
        <option value="all">Todos los tipos</option>{Object.entries(kindNames).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
      </select></label><label>Estado del elemento<select value={state} onChange={event => setState(event.target.value)}>
        <option value="all">Todos los estados</option>{Object.entries(stateNames).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
      </select></label></div></ModuleHeading>
    {error && <p role="alert" className="control-error">No se pudieron actualizar los elementos del mapa. El resto del dashboard sigue disponible.</p>}
    {points === null ? <p className="empty">{error ? 'Sin ubicaciones disponibles. Usa Actualizar para reintentar.' : 'Cargando ubicaciones desde FastAPI…'}</p> : <>
      <div className="map-layout"><LeafletMap points={visible} selectedKey={selectedKey} onSelect={setSelectedKey} />
        <div className="map-directory"><p className="map-legend"><span className="status-normal">● Normal</span><span className="status-warning">● Advertencia</span><span className="status-critical">● Alerta</span></p>
          <p className="map-count">{visible.length} elementos visibles</p>
          {selected && <div className="map-selection" aria-live="polite"><strong>{selected.label}</strong><p>{stateNames[selected.status]} · {selected.description}</p>
            <small>{selected.latitude.toFixed(6)}, {selected.longitude.toFixed(6)} · coordenadas demostrativas</small>
            {onReportLocation && <button className="inline-action" onClick={() => onReportLocation(selected)}>Crear reporte aquí →</button>}</div>}
          {!visible.length ? <p className="empty">No hay elementos para estos filtros.</p> : <ul>{visible.map(point => {
            const key = `${point.kind}:${point.id}`
            return <li key={key}><button className={selectedKey === key ? 'selected' : ''} onClick={() => setSelectedKey(key)}>
              <span className={`point-status status-${point.status}`}>●</span><span><strong>{point.label}</strong><small>{kindNames[point.kind]} · {stateNames[point.status]}</small></span>
            </button></li>
          })}</ul>}
        </div></div>
      <p className="panel-note">Selecciona un marcador o un elemento de la lista. Los colores de sectores y tanques reflejan las alertas de sus sensores.
        La cartografía requiere internet; no se descargan mapas para uso sin conexión.</p>
    </>}
  </section>
}
