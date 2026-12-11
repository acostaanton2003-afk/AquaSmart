import { useEffect, useState } from 'react'
import { checkHealth } from './api/health'

type ConnectionStatus = 'checking' | 'connected' | 'unavailable'
const messages: Record<ConnectionStatus, string> = {
  checking: 'Comprobando conexión…',
  connected: 'Backend conectado',
  unavailable: 'Backend no disponible. Revisa su ejecución y la URL configurada.',
}

export default function App() {
  const [status, setStatus] = useState<ConnectionStatus>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 5000)
    let active = true
    setStatus('checking')
    checkHealth(controller.signal)
      .then(() => {
        if (active) {
          setStatus('connected')
        }
      })
      .catch(() => {
        if (active) {
          setStatus('unavailable')
        }
      })
      .finally(() => window.clearTimeout(timeout))
    return () => {
      active = false
      controller.abort()
      window.clearTimeout(timeout)
    }
  }, [attempt])

  return (
    <main className="shell">
      <header>
        <span className="brand-mark" aria-hidden="true">≈</span>
        <span>AquaSmart</span>
      </header>
      <section className="intro" aria-labelledby="title">
        <p className="eyebrow">TECNOLOGÍAS EMERGENTES · CEUTEC HONDURAS</p>
        <h1 id="title">El agua nos conecta.</h1>
        <p className="description">
          AquaSmart es un prototipo académico de gestión inteligente del recurso
          hídrico para una residencial ficticia en San Pedro Sula.
        </p>
        <p className="notice">
          Infraestructura y sensores simulados. Sin integración oficial con Aguas
          de San Pedro.
        </p>
        <div className="connection">
          <p role="status" className={status}>
            <span aria-hidden="true" className="dot" />
            {messages[status]}
          </p>
          <button
            onClick={() => setAttempt(value => value + 1)}
            disabled={status === 'checking'}
          >
            Comprobar conexión
          </button>
        </div>
      </section>
      <footer>
        Fase 01 · Entorno y estructura base. Dashboard, mapa, reportes y realidad
        aumentada pendientes.
      </footer>
    </main>
  )
}
