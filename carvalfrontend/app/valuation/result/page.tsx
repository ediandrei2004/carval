"use client"

import Link from "next/link"
import { useCallback, useEffect, useRef, useState } from "react"
import CarSilhouette, { kindForSegment } from "../../../components/CarSilhouette"
import DepreciationCurve, { interpolate } from "../../../components/DepreciationCurve"
import { DRIVE, FUEL, PriceScale } from "../../../components/ListingParts"
import Odometer from "../../../components/Odometer"
import PriceDrivers from "../../../components/PriceDrivers"
import Section from "../../../components/Section"
import Topbar from "../../../components/Topbar"
import {
  CurvePoint,
  Deal,
  PredictionRequest,
  PredictionResponse,
  predictCar,
  predictCurve,
} from "../../../lib/api"
import { eur, num } from "../../../lib/format"
import { loadLines, loadMakes } from "../../../lib/lookup"

type StoredValuation = {
  formData: PredictionRequest
  result: PredictionResponse
}

const KM_MAX = 300000
const KM_STEP = 1000
const CURVE_STEP = 10000
const CURVE_MILEAGES = Array.from(
  { length: KM_MAX / CURVE_STEP + 1 },
  (_, i) => i * CURVE_STEP
)
const WAYPOINTS = [50000, 100000, 200000]

// The API fits the curve around the car's own mileage, so it must be asked at the same km as the
// price (and include that exact point), or the two disagree: a car at 0 km fits a different curve.
function curveKm(km: number) {
  return Array.from(new Set([...CURVE_MILEAGES, km])).sort((a, b) => a - b)
}

// The API also lists what it took into account; these repeat the price breakdown, so only the
// sentences that add something are shown (which generation it assumed, what to fill in next).
const REPEATS_DRIVERS = /factored into|accounted for|^Price based on|^Estimate in EUR/

function DealPill({ verdict }: { verdict: Deal["verdict"] }) {
  const good = verdict === "good deal"
  const neutral = verdict === "fair"
  const text = { "suspiciously low": "Suspiciously low", "good deal": "Good deal", fair: "Fair price", overpriced: "Overpriced", "far above market": "Far above market" }[verdict]
  return (
    <span
      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        good ? "bg-accent/15 text-accent" : neutral ? "bg-panel2 text-ink2" : "border border-ink3 text-ink"
      }`}
    >
      {text}
    </span>
  )
}

export default function ValuationResultPage() {
  const [valuation] = useState<StoredValuation | null>(() => {
    if (typeof window === "undefined") return null
    const raw = sessionStorage.getItem("carval:last-valuation")
    if (!raw) return null
    try {
      return JSON.parse(raw) as StoredValuation
    } catch {
      sessionStorage.removeItem("carval:last-valuation")
      return null
    }
  })

  const base = valuation?.formData
  const [km, setKm] = useState(base?.mileage ?? 100000)
  const [year, setYear] = useState(base?.year ?? 2018)
  const [result, setResult] = useState<PredictionResponse | null>(valuation?.result ?? null)
  const [serverKm, setServerKm] = useState(base?.mileage ?? 0)
  const [curve, setCurve] = useState<CurvePoint[]>([])
  const [olderPrice, setOlderPrice] = useState<number | null>(null)
  const [segment, setSegment] = useState("")
  const [askingText, setAskingText] = useState("")
  const [asking, setAsking] = useState<number | null>(null)
  const [dealLoading, setDealLoading] = useState(false)

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  // one request object for the current car at a given km/year (plus the asking price, once entered)
  const carAt = useCallback(
    (mileage: number, regYear: number): PredictionRequest => ({
      ...(base as PredictionRequest),
      mileage,
      year: regYear,
      asking_price: asking ?? undefined,
    }),
    [base, asking]
  )

  // the curve + year-over-year price for the car as submitted; queryModel keeps them up to date after that
  useEffect(() => {
    if (!base) return
    const controller = new AbortController()

    predictCurve(carAt(km, year), curveKm(km), controller.signal)
      .then((r) => setCurve(r.points))
      .catch(() => {})

    predictCar(carAt(km, year - 1), controller.signal)
      .then((r) => setOlderPrice(r.predicted_price))
      .catch(() => {})

    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [base])

  // the body type, for the drawing next to the car's name
  useEffect(() => {
    if (!base) return
    loadMakes()
      .then((makes) => {
        const make = makes.find((m) => m.name === base.manufacturer)
        return make ? loadLines(make.slug) : []
      })
      .then((lines) => setSegment(lines.find((l) => l.line === base.model)?.segment ?? ""))
      .catch(() => {})
  }, [base])

  // debounced exact prediction; the last curve gives instant feedback in between
  const queryModel = useCallback(
    (mileage: number, regYear: number) => {
      if (!base) return
      if (debounceRef.current) clearTimeout(debounceRef.current)
      debounceRef.current = setTimeout(() => {
        abortRef.current?.abort()
        const controller = new AbortController()
        abortRef.current = controller
        predictCar(carAt(mileage, regYear), controller.signal)
          .then((r) => {
            setResult(r)
            setServerKm(mileage)
          })
          .catch(() => {})
        predictCurve(carAt(mileage, regYear), curveKm(mileage), controller.signal)
          .then((r) => setCurve(r.points))
          .catch(() => {})
        predictCar(carAt(mileage, regYear - 1), controller.signal)
          .then((r) => setOlderPrice(r.predicted_price))
          .catch(() => {})
      }, 200)
    },
    [base, carAt]
  )

  if (!valuation || !base || !result) {
    return (
      <main className="min-h-screen text-ink">
        <Topbar />
        <section className="mx-auto flex min-h-[70vh] max-w-2xl flex-col items-center justify-center px-4 text-center">
          <h1 className="font-display text-4xl font-bold tracking-tight md:text-5xl">No car to show yet</h1>
          <p className="mt-3 text-ink2">Tell us about a car first, and its price will appear here.</p>
          <Link href="/valuation" className="btn-primary mt-6">
            Value a car
          </Link>
        </section>
      </main>
    )
  }

  // displayed price: exact server result when it matches the slider position,
  // otherwise interpolate the model curve for instant feedback until the
  // debounced request lands
  const price =
    km === serverKm || curve.length === 0
      ? result.predicted_price
      : interpolate(curve, km)

  // calibrated bands from the API, scaled to the displayed price while the slider moves
  const scale = (v: number) => (price * v) / result.predicted_price
  const low = scale(result.price_range_low)
  const high = scale(result.price_range_high)
  const typicalLow = scale(result.typical_low)
  const typicalHigh = scale(result.typical_high)
  const deal = asking !== null ? result.deal : null

  function checkDeal(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const n = Number(askingText.replace(/[^\d.]/g, ""))
    if (!n) return
    setAsking(n)
    setDealLoading(true)
    predictCar({ ...carAt(km, year), asking_price: n })
      .then((r) => {
        setResult(r)
        setServerKm(km)
      })
      .catch(() => {})
      .finally(() => setDealLoading(false))
  }

  const perMonth = olderPrice !== null ? Math.max(price - olderPrice, 0) / 12 : null
  // averaged over the next 50,000 km: the curve has flat stretches, where a single step would say €0
  const kmAhead = Math.min(km + 50000, KM_MAX)
  const perThousandKm =
    curve.length > 0 && kmAhead > km
      ? Math.max((interpolate(curve, km) - interpolate(curve, kmAhead)) / ((kmAhead - km) / 1000), 0)
      : null

  function onSlider(value: number) {
    setKm(value)
    queryModel(value, year)
  }

  function onYear(next: number) {
    const clamped = Math.min(Math.max(next, Math.min(base?.year ?? 2000, 2000)), new Date().getFullYear())
    setYear(clamped)
    queryModel(km, clamped)
  }

  const carName = `${base.manufacturer} ${base.variant && base.variant !== base.model ? base.variant : base.model}`
  const specs = [
    `${num(km)} km`,
    base.engine || (base.fuel_type ? FUEL[base.fuel_type] ?? base.fuel_type : null),
    base.transmission,
    base.drivetrain ? DRIVE[base.drivetrain] ?? base.drivetrain : null,
    base.exterior_color,
  ].filter(Boolean)
  const notes = result.explanations.filter((x) => !REPEATS_DRIVERS.test(x))

  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      <div className="mx-auto max-w-[1360px] px-4 pb-20 pt-6 md:px-8">
        <header className="flex flex-wrap items-center gap-x-5 gap-y-2">
          {segment ? <CarSilhouette kind={kindForSegment(segment)} className="hidden w-28 shrink-0 text-ink3 sm:block" /> : null}
          <div className="min-w-0 flex-1 basis-64">
            <h1 className="font-display text-3xl font-bold tracking-tight md:text-5xl">
              {year} {carName}
            </h1>
            <p className="mt-1 text-ink2">{specs.join(" · ")}</p>
          </div>
          <Link href="/valuation" className="btn-ghost !px-4 !py-2 !text-sm">
            Value another car
          </Link>
        </header>

        <div className="mt-6 grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
          {/* the price: first on phones, stays in view beside the slider on wide screens */}
          <div className="lg:order-2">
            <aside className="rounded-2xl border border-line bg-panel p-6 lg:sticky lg:top-20">
              <p className="text-sm text-ink3">We&apos;d price it at</p>
              <p className="font-display mt-1 flex items-baseline text-5xl font-bold md:text-6xl">
                <span aria-hidden="true">€</span>
                <Odometer value={price} />
              </p>

              <PriceScale
                l={{ fair_price: price, low, high, typical_low: typicalLow, typical_high: typicalHigh, price: asking }}
                showFair={false}
              />

              <p className="mt-3 text-sm leading-6 text-ink2">
                Eight in ten cars like this ask between {eur(low)} and {eur(high)}. The darker part of the bar is where
                the middle half sits.
              </p>
              <p className="mt-2 text-xs leading-5 text-ink3">
                {result.support.comparable_listings > 0
                  ? `Compared with ${num(result.support.comparable_listings)} similar listings. `
                  : ""}
                {result.support.note}
              </p>

              <form onSubmit={checkDeal} className="mt-5 border-t border-line pt-5">
                <label htmlFor="asking-price" className="font-semibold">
                  Found one for sale?
                </label>
                <p className="text-sm text-ink3">Enter its price and we&apos;ll tell you if it&apos;s a good deal.</p>
                <div className="mt-3 flex gap-2">
                  <input
                    id="asking-price"
                    inputMode="numeric"
                    value={askingText}
                    onChange={(e) => setAskingText(e.target.value)}
                    placeholder={`e.g. ${num(price)}`}
                    className="field min-w-0"
                    autoComplete="off"
                  />
                  <button type="submit" className="btn-primary shrink-0 !px-5 !py-2.5" disabled={dealLoading || !askingText}>
                    {dealLoading ? "Checking…" : "Check"}
                  </button>
                </div>
                {deal && asking !== null ? (
                  <div className="mt-3" aria-live="polite">
                    <DealPill verdict={deal.verdict} />
                    <p className="mt-2 text-sm leading-6 text-ink2">
                      {eur(asking)} is {Math.abs(deal.difference_pct).toFixed(0)}%{" "}
                      {deal.difference_pct >= 0 ? "above" : "below"} our price. {deal.note}
                    </p>
                  </div>
                ) : null}
              </form>

              <p className="mt-5 border-t border-line pt-4 text-xs leading-5 text-ink3">
                Our price is what sellers in Western Europe ask for cars like this one. Private sales and other markets
                often land lower.
              </p>
            </aside>
          </div>

          <div className="min-w-0 space-y-10 lg:order-1">
            <Section title="What if?" kicker="Move the kilometres or the year and watch the price change.">
              <div className="rounded-xl border border-line bg-panel p-4 md:p-5">
                <div className="grid items-end gap-6 md:grid-cols-[1fr_minmax(180px,220px)]">
                  <div>
                    <div className="mb-2 flex items-baseline justify-between gap-3">
                      <label htmlFor="km-slider" className="text-sm font-medium text-ink2">
                        Kilometres
                      </label>
                      <output htmlFor="km-slider" className="font-display text-2xl font-bold tabular-nums">
                        {num(km)} km
                      </output>
                    </div>
                    <input
                      id="km-slider"
                      type="range"
                      className="cockpit-range"
                      min={0}
                      max={KM_MAX}
                      step={KM_STEP}
                      value={km}
                      style={{ "--pct": `${(km / KM_MAX) * 100}%` } as React.CSSProperties}
                      onChange={(e) => onSlider(Number(e.target.value))}
                    />
                  </div>
                  <div>
                    <p className="mb-2 text-sm font-medium text-ink2">Year</p>
                    <div className="stepper">
                      <button type="button" aria-label="Older year" onClick={() => onYear(year - 1)}>
                        −
                      </button>
                      <span className="stepper-val">{year}</span>
                      <button type="button" aria-label="Newer year" onClick={() => onYear(year + 1)}>
                        +
                      </button>
                    </div>
                  </div>
                </div>

                {/* on phones the price card has scrolled away by now */}
                <p className="mt-3 flex items-baseline justify-between gap-3 border-t border-line pt-3 lg:hidden">
                  <span className="text-sm text-ink3">Price</span>
                  <span className="font-display text-2xl font-bold tabular-nums">{eur(price)}</span>
                </p>

                <div className="mt-4">
                  <DepreciationCurve points={curve} currentKm={km} currentPrice={price} />
                </div>
                <p className="mt-2 text-xs text-ink3">The shaded band shows where eight in ten similar cars sit.</p>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                {WAYPOINTS.map((wkm) => {
                  const wv = curve.length > 0 ? interpolate(curve, wkm) : null
                  const d = wv !== null ? Math.round((wv - price) / 100) * 100 : null
                  return (
                    <div key={wkm} className="rounded-xl border border-line bg-panel px-4 py-3">
                      <p className="text-xs text-ink3">At {num(wkm)} km</p>
                      <p className="font-display text-2xl font-bold tabular-nums">
                        {wv !== null ? eur(Math.round(wv / 100) * 100) : "–"}
                      </p>
                      {d !== null ? (
                        <p className="text-xs text-ink3">
                          {d === 0 ? "About the same" : `${eur(Math.abs(d))} ${d > 0 ? "more" : "less"} than now`}
                        </p>
                      ) : null}
                    </div>
                  )
                })}
              </div>

              {perMonth !== null && perThousandKm !== null && perMonth >= 1 && perThousandKm >= 1 ? (
                <p className="mt-4 text-ink2">
                  Right now this car loses about <b className="text-ink">{eur(perMonth)} a month</b> just by getting
                  older, and about <b className="text-ink">{eur(perThousandKm)} for every 1,000 km</b> you drive.
                </p>
              ) : null}
            </Section>

            <Section
              title="Why it's priced like this"
              kicker="Starting from the average car in our data, what each part of this car adds or takes away."
            >
              {result.drivers?.length ? (
                <PriceDrivers baseline={result.baseline_price} price={result.predicted_price} drivers={result.drivers} />
              ) : null}
              {notes.length ? (
                <ul className="mt-6 space-y-2 text-sm leading-6 text-ink2">
                  {notes.map((note) => (
                    <li key={note} className="rounded-lg bg-panel2 px-4 py-3">
                      {note}
                    </li>
                  ))}
                </ul>
              ) : null}
            </Section>
          </div>
        </div>
      </div>
    </main>
  )
}
