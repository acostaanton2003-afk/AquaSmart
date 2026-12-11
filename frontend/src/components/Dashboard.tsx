import type { Overview } from '../api/monitoring'
import { HistoryChart, measurementTime } from './HistoryChart'
import { Icon, type IconName } from './Icon'

function Empty({ children }: { children: string }) { return <p className="empty">{children}</p> }

export function Dashboard({ data, refreshKey }: { data: Overview; refreshKey: number }) {
  const { summary } = data
  const stats: { label: string; value: number; detail: string; icon: IconName; tone: string }[] = [
    { label: 'Tanques', value: summary.tanks, detail: `${summary.sectors} sectores en la residencial`, icon: 'tank', tone: 'blue' },
    { label: 'Sensores', value: summary.sensors, detail: `${summary.sensors_with_readings} con muestras registradas`, icon: 'sensor', tone: 'cyan' },
    { label: 'Alertas activas', value: summary.active_alerts, detail: 'Históricas o detectadas por reglas', icon: 'alert', tone: 'amber' },
    { label: 'Incidentes abiertos', value: summary.open_incidents, detail: 'Incluye los que están en progreso', icon: 'incident', tone: 'violet' },
  ]
  const activeAlerts = data.alerts.filter(alert => alert.closed_at === null)
  return <>
    <section className="stats-grid" aria-label="Indicadores de la residencial">
      {stats.map(stat => <article className="stat-card" key={stat.label}>
        <div><p>{stat.label}</p><strong>{stat.value}</strong><span>{stat.detail}</span></div>
        <span className={`stat-icon ${stat.tone}`}><Icon name={stat.icon} /></span>
      </article>)}
    </section>
    <section id="tanks" className="tank-section" aria-labelledby="tanks-title">
      <div className="section-heading"><div><h2 id="tanks-title">El agua, tanque a tanque</h2><p>Último nivel sintético disponible · actualización automática.</p></div>
        <span className="subtle-tag">Capacidad y nivel</span></div>
      <div className="tanks-grid">{!data.tanks.length ? <Empty>No hay tanques registrados.</Empty> : data.tanks.map(tank => {
        const sensor = data.sensors.find(item => item.tank_id === tank.id && item.measurement_kind === 'level')
        const level = sensor?.latest_reading?.value ?? null
        const alert = activeAlerts.some(item => item.sensor_id === sensor?.id)
        return <article className="tank-card" key={tank.id}>
          <div className="tank-card-top"><span className="tank-symbol"><Icon name="tank" /></span>
            <span className={`badge ${alert ? 'critical' : level === null ? 'neutral' : 'info'}`}>
              {alert ? 'Alerta de nivel' : level === null ? 'Sin muestras' : 'Muestra disponible'}</span></div>
          <h3>{tank.name}</h3><p>{data.sectors.find(sector => sector.id === tank.sector_id)?.name ?? 'Sector sin identificar'}</p>
          <div className="tank-level"><strong>{level === null ? '—' : `${level}%`}</strong><span>nivel registrado</span></div>
          <div className={`water-track ${alert ? 'low' : ''}`} role="meter" aria-label={`Nivel de ${tank.name}`}
            aria-valuemin={0} aria-valuemax={100} aria-valuenow={level ?? undefined} aria-valuetext={level === null ? 'Sin muestras' : `${level}%`}>
            <span style={{ width: `${Math.min(100, Math.max(0, level ?? 0))}%` }} /></div>
          <div className="tank-meta"><span>Capacidad <b>{tank.capacity_m3} m³</b></span>
            <span>{sensor?.latest_reading ? measurementTime(sensor.latest_reading.measured_at) : 'Sin hora registrada'}</span></div>
        </article>
      })}</div>
    </section>
    <div className="analysis-grid"><HistoryChart sensors={data.sensors} tanks={data.tanks} refreshKey={refreshKey} />
      <section id="alerts" className="panel alerts-panel" aria-labelledby="alerts-title">
        <div className="panel-heading"><div><p className="eyebrow">ATENCIÓN Y SEGUIMIENTO</p><h2 id="alerts-title">Alertas activas</h2></div>
          <span className="count-pill">{activeAlerts.length}</span></div>
        {!activeAlerts.length ? <Empty>No hay alertas activas.</Empty> : <ul className="alert-list">{activeAlerts.map(alert => {
          const sensor = data.sensors.find(item => item.id === alert.sensor_id)
          return <li key={alert.id}><span className={`alert-icon ${alert.severity}`}><Icon name="alert" /></span><div>
            <span className={`severity-text ${alert.severity}`}>{alert.severity === 'critical' ? 'CRÍTICA' : 'ATENCIÓN'}</span>
            <p>{alert.message}</p><small>{alert.origin === 'simulation' ? 'Simulación IoT' : 'Histórica'} · {data.tanks.find(tank => tank.id === sensor?.tank_id)?.name} · {measurementTime(alert.opened_at)}</small>
          </div></li>
        })}</ul>}
        <p className="panel-note">Reglas configurables sobre mediciones sintéticas. Una posible fuga requiere verificación humana.</p>
        {data.alerts.some(alert => alert.closed_at !== null) && <details className="archived-alerts"><summary>Alertas archivadas ({data.alerts.filter(alert => alert.closed_at !== null).length})</summary>
          <ul>{data.alerts.filter(alert => alert.closed_at !== null).map(alert => <li key={alert.id}>
            <strong>{alert.origin === 'simulation' ? 'Simulación' : 'Histórica'}</strong> · {alert.message}</li>)}</ul>
        </details>}
      </section></div>
    <div className="detail-grid"><section id="sensors" className="panel" aria-labelledby="sensors-title">
      <div className="panel-heading"><div><p className="eyebrow">RED DE MONITOREO</p><h2 id="sensors-title">Estado de sensores</h2></div></div>
      {!data.sensors.length ? <Empty>No hay sensores registrados.</Empty> : <div className="table-scroll"><table className="sensor-table">
        <thead><tr><th>Sensor / tanque</th><th>Estado configurado</th><th>Última muestra</th></tr></thead>
        <tbody>{data.sensors.map(sensor => <tr key={sensor.id}><td><strong>{sensor.name}</strong>
          <small>{data.tanks.find(tank => tank.id === sensor.tank_id)?.name}</small></td>
          <td><span className={`badge ${sensor.status === 'enabled' ? 'info' : 'neutral'}`}>
            {sensor.status === 'enabled' ? 'Habilitado' : 'Deshabilitado'}</span>
            <small className={sensor.telemetry_status === 'offline' ? 'telemetry-offline' : 'telemetry-label'}>
              {sensor.telemetry_status === 'offline' ? 'Sin comunicación' : sensor.telemetry_status === 'online' ? 'Comunicación demo activa' : sensor.telemetry_status === 'pending' ? 'Esperando comunicación' : 'Histórico · sin simulación'}</small></td>
          <td>{sensor.latest_reading ? <>{sensor.latest_reading.value} <span className="muted">{sensor.unit}</span></> : <span className="muted">Sin muestras</span>}</td>
        </tr>)}</tbody></table></div>}
    </section>
    <section id="incidents" className="panel" aria-labelledby="incidents-title">
      <div className="panel-heading"><div><p className="eyebrow">BITÁCORA DE LA RESIDENCIAL</p><h2 id="incidents-title">Incidentes recientes</h2></div></div>
      {!data.incidents.length ? <Empty>No hay incidentes registrados.</Empty> : <ul className="incident-list">{data.incidents.map(incident =>
        <li key={incident.id}><span className={`incident-dot ${incident.status}`} /><div>
          <span className={`badge ${incident.status === 'resolved' ? 'resolved' : 'neutral'}`}>
            {{ open: 'Abierto', in_progress: 'En progreso', resolved: 'Resuelto' }[incident.status]}</span>
          <p>{incident.description}</p><small>{data.tanks.find(tank => tank.id === incident.tank_id)?.name} · {measurementTime(incident.created_at)}</small>
        </div></li>)}</ul>}
    </section></div>
  </>
}
