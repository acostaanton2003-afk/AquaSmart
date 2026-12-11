import { useState } from 'react'
import { incidentPhotoUrl } from '../api/monitoring'

export function IncidentThumbnail({ id, hasPhoto, onOpen }: { id: string; hasPhoto?: boolean; onOpen?: () => void }) {
  const [failed, setFailed] = useState(false)
  if (!hasPhoto || failed) return <span className="incident-no-photo">{failed ? 'Foto no disponible' : 'Sin fotografía'}</span>
  return <button className="incident-thumbnail" type="button" onClick={onOpen} aria-label="Ver evidencia del incidente">
    <img src={incidentPhotoUrl(id)} alt="Miniatura de evidencia sintética" loading="lazy" decoding="async" width="64" height="64" onError={() => setFailed(true)} />
  </button>
}
