import { useEffect, useRef, useState } from 'react'
import { controlSimulation, fetchSimulation, type Scenario, type SimulationState } from '../api/monitoring'

export const scenarioNames: Record<Scenario, string> = {
  normal: 'Normal · baja demanda', low_level: 'Nivel bajo · tanque 1',
  leak: 'Posible fuga · tanque 2', offline: 'Sin comunicación · sensor de salida del tanque 3',
}

export function SimulationPanel({ refreshKey, onChange }: { refreshKey: number; onChange: () => void }) {
  const [state, setState] = useState<SimulationState | null>(null)
  const [scenario, setScenario] = useState<Scenario>('normal')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const command = useRef<AbortController | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const timeout = window.setTimeout(() => controller.abort(), 8000)
    fetchSimulation(controller.signal).then(result => { if (active) { setState(result); setError(false) } })
      .catch(() => { if (active) setError(true) })
      .finally(() => window.clearTimeout(timeout))
    return () => { active = false; controller.abort(); window.clearTimeout(timeout) }
  }, [refreshKey])
  useEffect(() => () => command.current?.abort(), [])

  async function send(action: 'start' | 'pause' | 'reset') {
    if (command.current) return
    const controller = new AbortController()
    command.current = controller
    const timeout = window.setTimeout(() => controller.abort(), 8000)
    setBusy(true)
    setError(false)
    try {
      const result = await controlSimulation(action, scenario, controller.signal)
      setState(result)
      if (action === 'reset') setScenario('normal')
      onChange()
    } catch {
      setError(true)
    } finally {
      window.clearTimeout(timeout)
      command.current = null
      setBusy(false)
    }
  }
  return <section id="simulation" className="panel simulation-panel" aria-labelledby="simulation-title">
    <div className="panel-heading"><div><p className="eyebrow">LABORATORIO IoT · SOLO EN MEMORIA</p><h2 id="simulation-title">Control de simulación</h2></div>
      <span className={`badge ${state?.running ? 'resolved' : 'neutral'}`}>{state?.running ? 'En ejecución' : 'Pausada'}</span></div>
    <div className="simulation-body"><label>Escenario IoT<select value={scenario} onChange={event => setScenario(event.target.value as Scenario)} disabled={busy}>
      {Object.entries(scenarioNames).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
    </select></label><div className="simulation-actions">
      <button className="primary-button" disabled={busy || !state} onClick={() => send('start')}>{state?.running ? 'Aplicar escenario' : 'Iniciar simulación'}</button>
      <button disabled={busy || !state?.running} onClick={() => send('pause')}>Pausar simulación</button>
      <button disabled={busy || !state} onClick={() => send('reset')}>Restablecer escenario</button>
    </div>
    <p className="simulation-status" aria-live="polite">{state ? `${scenarioNames[state.scenario]} · ${state.tick_count} ciclos · actualización cada ${state.interval_seconds} s` : 'Preparando simulador…'}</p>
    {error && <p role="alert" className="control-error">No se pudo consultar o controlar la simulación. Se reintentará con la actualización.</p>}
    {state?.last_error && <p role="alert" className="control-error">El simulador se pausó por un fallo. Restablece el escenario para continuar.</p>}
    <p className="simulation-explanation">Al aplicar un escenario se fijan condiciones iniciales demostrativas; no se afirma que un tanque físico cambie de nivel instantáneamente.
      Las alertas precargadas se archivan en memoria al iniciar. Restablecer recupera las mediciones originales y conserva reportes, fotos e historial de estados de esta sesión.</p>
    {state && <details className="rule-details"><summary>Reglas de detección configuradas · sin IA entrenada</summary><ul>
      <li>Nivel crítico menor a {state.rules.low_level_percent}% · recuperación desde {state.rules.recovery_level_percent}%.</li>
      <li>Salida mayor a {state.rules.outlet_threshold_lpm} L/min en el escenario de baja demanda.</li>
      <li>Salida − entrada mayor a {state.rules.imbalance_threshold_lpm} L/min durante {state.rules.imbalance_ticks} ciclos.</li>
      <li>Sin comunicación durante al menos {state.rules.offline_seconds} s. Una posible fuga requiere verificación humana.</li>
    </ul></details>}
    </div>
  </section>
}
