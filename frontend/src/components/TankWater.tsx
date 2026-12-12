import { useId } from 'react'

/** Decorative waves; TankCard owns the accessible meter and original measurement. */
export function TankWater({ level }: { level: number | null }) {
  const id = useId().replaceAll(':', '')
  const percent = Math.max(0, Math.min(100, level ?? 0))
  // Symmetric Bézier lobes have a zero mean; taper them near empty/full boundaries.
  const amplitude = Math.min(6, percent, 100 - percent)
  const wave = `M -100 0 C -83.333 ${-amplitude} -66.667 ${-amplitude} -50 0
    C -33.333 ${amplitude} -16.667 ${amplitude} 0 0
    C 16.667 ${-amplitude} 33.333 ${-amplitude} 50 0
    C 66.667 ${amplitude} 83.333 ${amplitude} 100 0
    C 116.667 ${-amplitude} 133.333 ${-amplitude} 150 0
    C 166.667 ${amplitude} 183.333 ${amplitude} 200 0 L 200 110 L -100 110 Z`

  return <svg className="tank-water-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false" data-level={percent}>
    <defs>
      <clipPath id={`${id}-clip`}><rect width="100" height="100" rx="14" /></clipPath>
      <linearGradient id={`${id}-fill`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="var(--water-top)" /><stop offset="100%" stopColor="var(--water-bottom)" />
      </linearGradient>
    </defs>
    <g clipPath={`url(#${id}-clip)`}>
      {percent > 0 && <g className="water-level" style={{ transform: `translateY(${100 - percent}%)` }}>
        <g className="water-wave water-wave-back"><path d={wave} fill={`url(#${id}-fill)`} /></g>
        <g className="water-wave water-wave-front"><path d={wave} fill={`url(#${id}-fill)`} /></g>
      </g>}
    </g>
  </svg>
}
