import { useEffect, useRef, useState } from 'react'
import * as L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { MapPoint } from '../api/monitoring'

const markerLabels = { residential: 'R', sector: 'S', tank: 'T', sensor: '●', incident: '!' }

export function LeafletMap({ points, selectedKey, onSelect, onPick }: {
  points: MapPoint[]; selectedKey: string; onSelect: (key: string) => void; onPick?: (latitude: number, longitude: number) => void
}) {
  const container = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const layer = useRef<L.LayerGroup | null>(null)
  const tiles = useRef<L.TileLayer | null>(null)
  const markers = useRef(new Map<string, L.Marker>())
  const fitted = useRef(false)
  const select = useRef(onSelect)
  select.current = onSelect
  const pick = useRef(onPick)
  pick.current = onPick
  const [tileError, setTileError] = useState(false)
  const [mapError, setMapError] = useState(false)
  useEffect(() => {
    if (!container.current) return
    fitted.current = false
    try {
      map.current = L.map(container.current, { scrollWheelZoom: false, maxZoom: 19 }).setView([15.502, -88.032], 16)
      map.current.on('click', event => pick.current?.(event.latlng.lat, event.latlng.lng))
      layer.current = L.layerGroup().addTo(map.current)
      if (import.meta.env.VITE_MAP_TILES_ENABLED !== 'false') {
        tiles.current = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
          maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
        }).on('tileerror', () => setTileError(true)).addTo(map.current)
      } else setTileError(true)
      const resize = () => map.current?.invalidateSize()
      const observer = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null
      observer?.observe(container.current)
      window.addEventListener('resize', resize)
      return () => { observer?.disconnect(); window.removeEventListener('resize', resize); map.current?.remove(); map.current = null }
    } catch {
      map.current?.remove()
      map.current = null
      setMapError(true)
    }
  }, [])
  useEffect(() => {
    if (!map.current || !layer.current) return
    layer.current.clearLayers()
    markers.current.clear()
    for (const point of points) {
      const key = `${point.kind}:${point.id}`
      const marker = L.marker([point.latitude, point.longitude], {
        icon: L.divIcon({ className: `demo-marker marker-${point.kind} marker-${point.status}`,
          html: `<span>${markerLabels[point.kind]}</span>`, iconSize: point.kind === 'sensor' ? [18, 18] : [28, 28], iconAnchor: point.kind === 'sensor' ? [9, 9] : [14, 14] }),
        title: point.label, keyboard: true,
      })
      const popup = document.createElement('div')
      const title = document.createElement('strong')
      title.textContent = point.label
      const description = document.createElement('p')
      description.textContent = point.description
      popup.append(title, description)
      marker.bindPopup(popup).on('click', () => select.current(key)).addTo(layer.current)
      markers.current.set(key, marker)
      if (selectedKey === key) marker.openPopup()
    }
    if (!fitted.current && points.length) {
      map.current.fitBounds(L.latLngBounds(points.map(point => [point.latitude, point.longitude])), { padding: [35, 35], maxZoom: 17 })
      fitted.current = true
    }
  }, [points, selectedKey])
  useEffect(() => {
    const marker = markers.current.get(selectedKey)
    if (marker && map.current) { map.current.setView(marker.getLatLng(), 19); marker.openPopup() }
  }, [selectedKey])
  return <div className="map-canvas-wrap">
    {(tileError || mapError) && <div className="map-warning" role="status">{mapError ? 'No se pudo iniciar el mapa.' : 'Fondo cartográfico no disponible.'} Los elementos y su lista siguen disponibles.
      {!mapError && import.meta.env.VITE_MAP_TILES_ENABLED !== 'false' && <button onClick={() => { setTileError(false); tiles.current?.redraw() }}>Reintentar fondo</button>}</div>}
    <div ref={container} className="map-canvas" aria-label="Mapa interactivo de ubicaciones demostrativas" />
    <p className="map-attribution">Ubicaciones ficticias · © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a></p>
  </div>
}
