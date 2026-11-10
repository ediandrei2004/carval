import { eur, eurK } from "../lib/format"
import CarSilhouette, { kindForSegment } from "./CarSilhouette"

// Pieces shared by the home page's listing window (ListingStrip) and the listing page
// (app/listings/[id]): the listing type, labels, the verdict pill, the photo, the price scale.

export type Listing = {
  id: string
  title: string | null
  photo: string | null
  make: string
  model: string
  generation: string | null
  segment: string
  year: number
  reg_month: number | null
  mileage: number
  fuel: string
  gearbox: string
  drivetrain: string | null
  hp: number
  liters: number
  colour: string | null
  interior: string | null
  country: string | null
  price: number
  fair_price: number
  low: number
  high: number
  typical_low: number
  typical_high: number
  comparable: number
  verdict: string
  difference: number
  drivers: { factor: string; detail: string; eur: number }[]
}

export const FUEL: Record<string, string> = {
  Gasoline: "Petrol",
  Diesel: "Diesel",
  Electric: "Electric",
  "Electric/Gasoline": "Petrol hybrid",
  "Electric/Diesel": "Diesel hybrid",
  LPG: "LPG",
  CNG: "Natural gas",
  Ethanol: "Ethanol",
}
export const DRIVE: Record<string, string> = { "4WD": "All-wheel drive", "Front Wheel Drive": "Front-wheel drive", "Rear Wheel Drive": "Rear-wheel drive" }
export const COUNTRY: Record<string, string> = {
  DE: "Germany", IT: "Italy", NL: "Netherlands", BE: "Belgium", AT: "Austria", ES: "Spain", FR: "France", LU: "Luxembourg",
}

export function name(l: Listing) {
  return l.title ?? `${l.make} ${l.model}`
}

export function Verdict({ v }: { v: string }) {
  if (v === "good deal")
    return <span className="rounded-full bg-accent/15 px-2.5 py-0.5 text-xs font-semibold text-accent">Good deal</span>
  if (v === "fair")
    return <span className="rounded-full bg-panel2 px-2.5 py-0.5 text-xs font-semibold text-ink2">Fair price</span>
  return <span className="rounded-full border border-line px-2.5 py-0.5 text-xs font-semibold text-ink3">Above market</span>
}

export function Picture({ l, className }: { l: Listing; className: string }) {
  if (l.photo) {
    // eslint-disable-next-line @next/next/no-img-element -- small static demo photos; no optimizer needed
    return <img src={l.photo} alt={`${l.year} ${name(l)}`} className={`${className} object-cover`} draggable={false} />
  }
  return (
    <div className={`${className} grid place-items-center bg-panel2`}>
      <CarSilhouette kind={kindForSegment(l.segment)} className="w-1/2 text-ink3" />
    </div>
  )
}

type Scale = Pick<Listing, "fair_price" | "low" | "high" | "typical_low" | "typical_high"> & { price: number | null }

/** The usual range as a bar, with our fair price marked on it, plus the asking price when there is one.
 *  showFair=false leaves out the written fair price, for pages that already show it large. */
export function PriceScale({ l, showFair = true }: { l: Scale; showFair?: boolean }) {
  const asking = l.price
  const lo = Math.min(l.low, asking ?? l.low) * 0.97
  const hi = Math.max(l.high, asking ?? l.high) * 1.03
  const pos = (v: number) => ((v - lo) / (hi - lo)) * 100
  const at = (v: number) => `${pos(v)}%`
  // labels centred on a mark, but kept clear of the range-end numbers at the edges
  const label = (v: number) => `${Math.min(80, Math.max(20, pos(v)))}%`
  // an asking price outside the range takes the far end; the range numbers move in to the range's own ends
  const below = asking !== null && asking < l.low
  const above = asking !== null && asking > l.high
  return (
    <div className="mt-4">
      {/* our fair price, written right above its own mark on the bar */}
      {showFair ? (
        <div className="relative h-11">
          <div className="absolute bottom-0 -translate-x-1/2 text-center" style={{ left: label(l.fair_price) }}>
            <p className="text-xs text-ink3">Our fair price</p>
            <p className="font-display text-xl font-bold leading-tight tabular-nums">{eur(l.fair_price)}</p>
          </div>
        </div>
      ) : null}
      <div className="relative mt-1.5 h-2.5 rounded-full bg-panel2">
        <div className="absolute inset-y-0 rounded-full bg-accent/20" style={{ left: at(l.low), right: `calc(100% - ${at(l.high)})` }} />
        <div className="absolute inset-y-0 rounded-full bg-accent/45" style={{ left: at(l.typical_low), right: `calc(100% - ${at(l.typical_high)})` }} />
        <div className="absolute -top-1.5 h-[22px] w-0.5 -translate-x-1/2 bg-ink" style={{ left: at(l.fair_price) }} />
        {asking !== null ? (
          <div
            className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-panel bg-ink"
            style={{ left: at(asking) }}
          />
        ) : null}
      </div>
      {/* the asking price dot names itself; the ends show the usual range */}
      <div className="relative mt-1.5 h-5 text-sm tabular-nums">
        <span className="absolute text-ink2" style={{ left: below ? `${Math.max(pos(l.low), 14)}%` : 0 }}>
          {eurK(l.low)}
        </span>
        {asking !== null ? (
          <span
            className={`absolute text-xs text-ink3 ${below || above ? "" : "-translate-x-1/2"}`}
            style={below ? { left: 0 } : above ? { right: 0 } : { left: label(asking) }}
          >
            asking
          </span>
        ) : null}
        <span className="absolute text-ink2" style={{ right: above ? `${Math.max(100 - pos(l.high), 14)}%` : 0 }}>
          {eurK(l.high)}
        </span>
      </div>
    </div>
  )
}
