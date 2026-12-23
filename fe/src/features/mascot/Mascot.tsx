import { useId } from 'react'
import { MOODS, type MascotMood, type MoodSpec } from './moods'
import './mascot.css'

const INK = '#27214a'

const shade = (color: string, amount: number) =>
  `color-mix(in srgb, ${color}, ${amount > 0 ? '#fff' : INK} ${Math.abs(amount)}%)`

function Eye({ x, kind, side }: { x: number; kind: MoodSpec['eyes']; side: 'left' | 'right' }) {
  if (kind === 'happy' || (kind === 'wink' && side === 'right')) {
    return <path d={`M${x - 19} 166 Q${x} 138 ${x + 19} 166`} fill="none" stroke={INK} strokeWidth="8" strokeLinecap="round" />
  }
  const ry = kind === 'wide' ? 33 : 28
  const pupil = kind === 'tiny' ? 7 : kind === 'wide' ? 11 : 14
  return (
    <g className="mascot-eye">
      <ellipse cx={x} cy="160" rx="23" ry={ry} fill="#fff" stroke={INK} strokeWidth="5" />
      <circle cx={x} cy="165" r={pupil} fill={INK} />
      <circle cx={x + pupil * 0.4} cy={165 - pupil * 0.45} r={pupil * 0.34} fill="#fff" />
    </g>
  )
}

function Arm({ from, to, fill }: { from: number; to: readonly [number, number]; fill: string }) {
  const [x, y] = to
  const bend = from < 160 ? Math.min(x, from) - 16 : Math.max(x, from) + 16
  const d = `M${from} 188 Q${bend} ${(188 + y) / 2 + 24} ${x} ${y}`
  return (
    <g>
      <path d={d} fill="none" stroke={INK} strokeWidth="19" strokeLinecap="round" />
      <path d={d} fill="none" style={{ stroke: fill }} strokeWidth="9" strokeLinecap="round" />
      <circle cx={x} cy={y} r="17" fill="#fff6e3" stroke={INK} strokeWidth="5" />
    </g>
  )
}

export type MascotProps = {
  mood?: MascotMood
  /** Overrides the mood colour, for player skins. */
  color?: string
  size?: number
  animated?: boolean
  className?: string
}

/** Emi, the EmCoin mascot: one rig, any colour, eight emotions. */
export function Mascot({ mood = 'vui-ve', color, size = 240, animated = true, className = '' }: MascotProps) {
  const spec = MOODS[mood]
  const base = color ?? spec.color
  const id = useId().replace(/:/g, '')
  const [hx, hy] = spec.hand
  const rightHand = spec.rightHand ?? ([320 - hx, hy] as const)

  return (
    <svg
      viewBox="0 0 320 340"
      width={size}
      height={(size * 340) / 320}
      role="img"
      aria-label={`Emi — ${spec.label}`}
      className={`mascot ${animated ? `mascot--animated mascot--${mood}` : ''} ${className}`}
    >
      <defs>
        <radialGradient id={`${id}f`} cx="0.36" cy="0.3" r="0.85">
          <stop offset="0" style={{ stopColor: shade(base, 55) }} />
          <stop offset="0.55" style={{ stopColor: base }} />
          <stop offset="1" style={{ stopColor: shade(base, -22) }} />
        </radialGradient>
        <clipPath id={`${id}m`}><path d={spec.mouth} /></clipPath>
      </defs>
      <ellipse className="mascot-shadow" cx="160" cy="322" rx="78" ry="11" fill={INK} opacity="0.16" />
      <g className="mascot-body">
        {/* legs */}
        {[132, 188].map((x) => (
          <g key={x}>
            <path d={`M${x} 250 V302`} stroke={INK} strokeWidth="17" strokeLinecap="round" />
            <ellipse cx={x < 160 ? x - 8 : x + 8} cy="308" rx="25" ry="14" style={{ fill: shade(base, -30) }} stroke={INK} strokeWidth="5" />
          </g>
        ))}
        {/* sprout: the small heart that marks Emi */}
        <g className="mascot-sprout">
          <path d="M160 70 Q154 52 166 40" fill="none" stroke={INK} strokeWidth="7" strokeLinecap="round" />
          <path d="M168 44 C146 30 150 6 164 12 C168 14 170 18 170 20 C172 14 184 6 190 17 C196 30 182 40 168 44 Z" fill="#ff6f91" stroke={INK} strokeWidth="5" strokeLinejoin="round" />
        </g>
        {/* coin: extruded edge, then face */}
        <circle cx="172" cy="174" r="106" style={{ fill: shade(base, -40) }} stroke={INK} strokeWidth="6" />
        <circle cx="166" cy="174" r="106" fill="none" style={{ stroke: shade(base, -10) }} strokeWidth="10" strokeDasharray="3 9" />
        <circle cx="158" cy="172" r="106" fill={`url(#${id}f)`} stroke={INK} strokeWidth="6" />
        <circle cx="158" cy="172" r="89" fill="none" style={{ stroke: shade(base, 35) }} strokeWidth="5" />
        <path d="M84 140 Q100 98 142 84" fill="none" stroke="#fff" strokeWidth="11" strokeLinecap="round" opacity="0.55" />
        {/* face */}
        <Eye x={128} kind={spec.eyes} side="left" />
        <Eye x={192} kind={spec.eyes} side="right" />
        {spec.eyes === 'half' && [128, 192].map((x) => (
          <path key={x} d={`M${x - 26} 130 H${x + 26} V158 H${x - 26} Z`} style={{ fill: base, stroke: INK }} strokeWidth="5" strokeLinejoin="round" />
        ))}
        <path d={`M106 ${118 + spec.brow[1]} Q128 ${112 + (spec.brow[0] + spec.brow[1]) / 2} 148 ${118 + spec.brow[0]}`} fill="none" stroke={INK} strokeWidth="9" strokeLinecap="round" />
        <path d={`M214 ${118 + spec.brow[1]} Q192 ${112 + (spec.brow[0] + spec.brow[1]) / 2} 172 ${118 + spec.brow[0]}`} fill="none" stroke={INK} strokeWidth="9" strokeLinecap="round" />
        {[98, 222].map((x) => <ellipse key={x} cx={x} cy="198" rx="16" ry="10" fill="#ff6f91" opacity="0.45" />)}
        <path d={spec.mouth} fill={INK} stroke={INK} strokeWidth="5" strokeLinejoin="round" />
        {spec.tongue && <ellipse cx="166" cy="230" rx="22" ry="14" fill="#ff8fa8" clipPath={`url(#${id}m)`} />}
        {mood === 'buon-ba' && <path className="mascot-tear" d="M112 188 Q100 208 112 214 Q124 208 112 188 Z" fill="#dff4ff" stroke={INK} strokeWidth="4" />}
        <Arm from={60} to={spec.hand} fill={shade(base, -15)} />
        <Arm from={258} to={rightHand} fill={shade(base, -15)} />
      </g>
    </svg>
  )
}
