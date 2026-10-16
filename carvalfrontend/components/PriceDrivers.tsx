"use client"

import type { Driver } from "../lib/api"

type Props = {
  baseline: number
  price: number
  drivers: Driver[]
}

const SHOWN = 6 // the rest is folded into "Other factors"

function eur(n: number) {
  return `${n >= 0 ? "+" : "−"}EUR ${Math.round(Math.abs(n)).toLocaleString("en-US")}`
}

// Diverging bars: starting from the average listing, what moved this car's price.
// SHAP contributions add up exactly, so baseline + every row = the price.
export default function PriceDrivers({ baseline, price, drivers }: Props) {
  const top = drivers.slice(0, SHOWN)
  const rest = drivers.slice(SHOWN)
  const restSum = rest.reduce((s, d) => s + d.effect_eur, 0)
  const rows = rest.length
    ? [...top, { factor: "Other factors", detail: rest.map((d) => d.factor.toLowerCase()).join(", "), effect_eur: restSum, effect_pct: 0 }]
    : top
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.effect_eur)), 1)

  return (
    <div className="flex flex-col">
      <div className="flex items-baseline justify-between border-b border-line pb-3 text-sm">
        <span className="text-ink3">Average listing in our data</span>
        <span className="font-display font-semibold tabular-nums text-ink2">
          EUR {Math.round(baseline).toLocaleString("en-US")}
        </span>
      </div>

      {rows.map((r) => {
        const w = (Math.abs(r.effect_eur) / maxAbs) * 50
        const up = r.effect_eur >= 0
        return (
          <div
            key={r.factor}
            className="grid items-center gap-x-4 gap-y-1 border-b border-line py-3 md:grid-cols-[minmax(160px,220px)_minmax(0,1fr)_110px]"
          >
            <div className="min-w-0">
              <p className="text-[15px] text-ink">{r.factor}</p>
              <p className="truncate text-xs text-ink3" title={r.detail}>{r.detail}</p>
            </div>
            <div className="relative h-3" aria-hidden="true">
              <div className="absolute inset-y-[-4px] left-1/2 w-px bg-line" />
              <div
                className={`absolute inset-y-0 ${up ? "bg-accent" : "bg-ink3"}`}
                style={up ? { left: "50%", width: `${w}%` } : { right: "50%", width: `${w}%` }}
              />
            </div>
            <p className={`font-display text-[15px] font-semibold tabular-nums md:text-right ${up ? "text-ink" : "text-ink2"}`}>
              {eur(r.effect_eur)}
            </p>
          </div>
        )
      })}

      <div className="flex items-baseline justify-between pt-3 text-sm">
        <span className="text-ink3">Estimate for this car</span>
        <span className="font-display text-lg font-bold tabular-nums text-ink">
          EUR {Math.round(price).toLocaleString("en-US")}
        </span>
      </div>
    </div>
  )
}
