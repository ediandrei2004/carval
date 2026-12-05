import { eurK } from "../lib/format"

// The five price bands, mobile.de style (user's pick, 2026-12-05). They are the model's calibrated price spread for
// this exact car: the cheapest 10% · the next 15% · the middle half · the next 15% · the top 10%. The keys are the
// API's deal verdicts, so an asking price's verdict and its band always agree.
export const BANDS = [
  { key: "suspiciously low", name: "Very low" },
  { key: "good deal", name: "Good deal" },
  { key: "fair", name: "Fair" },
  { key: "overpriced", name: "Above average" },
  { key: "far above market", name: "High" },
] as const

export type BandEdges = { low: number; typicalLow: number; typicalHigh: number; high: number }

export function bandIndex(v: number, e: BandEdges): number {
  if (v < e.low) return 0
  if (v < e.typicalLow) return 1
  if (v <= e.typicalHigh) return 2
  if (v <= e.high) return 3
  return 4
}

// Every band gets the same width, as on mobile.de, so the narrow "good deal" band stays readable. Inside a band
// the position is linear; the two open-ended bands squeeze anything within 30% of their edge into their width.
function position(v: number, e: BandEdges): number {
  const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x))
  if (v < e.low) return 20 * clamp((v - 0.7 * e.low) / (0.3 * e.low), 0.1, 0.95)
  if (v > e.high) return 80 + 20 * clamp((v - e.high) / (0.3 * e.high), 0.05, 0.9)
  const edges = [e.low, e.typicalLow, e.typicalHigh, e.high]
  for (let i = 1; i < edges.length; i++) {
    if (v <= edges[i]) return 20 * i + 20 * ((v - edges[i - 1]) / Math.max(edges[i] - edges[i - 1], 1))
  }
  return 80
}

export default function PriceBands({ edges, marker }: { edges: BandEdges; marker: { value: number; label: string } }) {
  const at = position(marker.value, edges)
  const active = bandIndex(marker.value, edges)
  const ranges = [
    `under ${eurK(edges.low)}`,
    `${eurK(edges.low)}–${eurK(edges.typicalLow)}`,
    `${eurK(edges.typicalLow)}–${eurK(edges.typicalHigh)}`,
    `${eurK(edges.typicalHigh)}–${eurK(edges.high)}`,
    `over ${eurK(edges.high)}`,
  ]
  return (
    <div className="mt-5">
      {/* the marker names itself; its bubble stays inside the card, its pointer stays exact */}
      <div className="relative h-[58px]">
        <div
          className="absolute bottom-[14px] -translate-x-1/2 whitespace-nowrap rounded-[var(--radius)] px-3 py-1 text-center"
          style={{ left: `${Math.min(86, Math.max(14, at))}%`, background: `var(--band-${active + 1})`, color: `var(--band-on-${active + 1})` }}
        >
          <p className="text-[12px] leading-tight">{marker.label}</p>
          <p className="font-display text-[19px] font-bold leading-tight tabular-nums">{eurK(marker.value)}</p>
        </div>
        <div className="absolute bottom-0 h-[14px] w-0.5 -translate-x-1/2" style={{ left: `${at}%`, background: `var(--band-${active + 1})` }} />
      </div>
      <div className="grid grid-cols-5 gap-[3px]" aria-hidden="true">
        {BANDS.map((b, i) => (
          <div key={b.key} className={`h-2.5 ${i === 0 ? "rounded-l-full" : ""} ${i === 4 ? "rounded-r-full" : ""}`} style={{ background: `var(--band-${i + 1})` }} />
        ))}
      </div>
      <ul className="mt-2 grid grid-cols-5 gap-[3px] text-center">
        {BANDS.map((b, i) => (
          <li key={b.key} className={`rounded-[var(--radius)] px-0.5 py-1 ${i === active ? "bg-panel2" : ""}`}>
            <p className="text-[12px] font-semibold leading-tight" style={{ color: `var(--band-ink-${i + 1})` }}>{b.name}</p>
            <p className="mt-0.5 text-[11.5px] leading-tight text-ink2 tabular-nums">{ranges[i]}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}

// a verdict takes its band's colour (PriceBands), so the words and the bar match
export function verdictTone(v: string | null | undefined): string {
  const tone: Record<string, string> = {
    "suspiciously low": "text-[var(--band-ink-1)]", "good deal": "text-[var(--band-ink-2)]", fair: "text-[var(--band-ink-3)]",
    overpriced: "text-[var(--band-ink-4)]", "far above market": "text-[var(--band-ink-5)]",
  }
  return tone[v ?? ""] ?? "text-ink"
}
