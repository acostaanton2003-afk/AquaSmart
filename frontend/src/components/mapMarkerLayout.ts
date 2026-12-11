/** Offset icons in screen pixels; source coordinates and marker LatLng never change. */
export function layoutMarkers(points: { key: string; x: number; y: number }[]): Map<string, [number, number]> {
  const result = new Map<string, [number, number]>()
  const occupied: { x: number; y: number }[] = []
  const candidates: [number, number][] = [[0, 0]]
  for (let ring = 1; ring <= 6; ring++) {
    for (let index = 0; index < ring * 8; index++) {
      const angle = 2 * Math.PI * index / (ring * 8)
      candidates.push([Math.round(Math.cos(angle) * ring * 36), Math.round(Math.sin(angle) * ring * 36)])
    }
  }
  for (const point of [...points].sort((a, b) => a.key.localeCompare(b.key))) {
    const offset = candidates.find(([dx, dy]) => occupied.every(other => Math.hypot(point.x + dx - other.x, point.y + dy - other.y) >= 32)) ?? [0, 0]
    result.set(point.key, offset)
    occupied.push({ x: point.x + offset[0], y: point.y + offset[1] })
  }
  return result
}
