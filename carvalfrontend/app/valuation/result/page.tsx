"use client"

import Link from "next/link"
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import CarSilhouette, { kindForSegment } from "../../../components/CarSilhouette"
import DepreciationCurve, { interpolate } from "../../../components/DepreciationCurve"
import FormSelect from "../../../components/FormSelect"
import { chip } from "../../../components/FormStep"
import { DRIVE, FUEL } from "../../../components/ListingParts"
import Odometer from "../../../components/Odometer"
import PriceBands, { verdictTone } from "../../../components/PriceBands"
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
import { VERDICT_TEXT } from "../../../lib/listings"
import {
  enginesForYear,
  generationsForVariant,
  generationsForYear,
  loadLines,
  loadMakes,
  ModelLine,
  yearsFor,
} from "../../../lib/lookup"

type StoredValuation = {
  formData: PredictionRequest
  result: PredictionResponse
}

// The parts of the car that have to change together with the year: a 2014 A5 is an 8T, and has
// none of the F5's engines. Every request carries all three, so price, curve and drivers agree.
type Spec = { generation: string; engine: string; fuel_type: string }

function closest(years: number[], target: number) {
  return years.reduce((best, y) => (Math.abs(y - target) < Math.abs(best - target) ? y : best), years[0] ?? target)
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

// the verdict in its band's colour, the same words as the bar
function DealPill({ verdict }: { verdict: Deal["verdict"] }) {
  return <span className={`text-[15px] font-semibold ${verdictTone(verdict)}`}>{VERDICT_TEXT[verdict] ?? verdict}</span>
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
  const [line, setLine] = useState<ModelLine | null>(null)
  const [spec, setSpec] = useState<Spec>({
    generation: base?.generation ?? "",
    engine: base?.engine ?? "",
    fuel_type: base?.fuel_type ?? "",
  })
  const [askingText, setAskingText] = useState("")
  const [asking, setAsking] = useState<number | null>(null)
  const [dealLoading, setDealLoading] = useState(false)

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  const variant = useMemo(
    () => line?.variants.find((v) => v.name === base?.variant) ?? line?.variants[0] ?? null,
    [line, base]
  )
  // the car's own generation; in a changeover year with no choice made, the newer one, like the API assumes
  const ownGeneration = useMemo(() => {
    const built = generationsForYear(line, String(base?.year ?? ""))
    return built.length ? built.reduce((a, b) => (b.from > a.from ? b : a)).code : ""
  }, [line, base])

  // one request object for the current car at a given km/year (plus the asking price, once entered)
  const carAt = useCallback(
    (mileage: number, regYear: number, s: Spec = spec): PredictionRequest => ({
      ...(base as PredictionRequest),
      ...s,
      generation: s.generation || ownGeneration || undefined,
      mileage,
      year: regYear,
      asking_price: asking ?? undefined,
    }),
    [base, asking, spec, ownGeneration]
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

  // the catalog entry: body type for the drawing, plus this version's years, generations and engines
  useEffect(() => {
    if (!base) return
    loadMakes()
      .then((makes) => {
        const make = makes.find((m) => m.name === base.manufacturer)
        return make ? loadLines(make.slug) : []
      })
      .then((lines) => setLine(lines.find((l) => l.line === base.model) ?? null))
      .catch(() => {})
  }, [base])

  // debounced exact prediction; the last curve gives instant feedback in between
  const queryModel = useCallback(
    (mileage: number, regYear: number, s: Spec = spec) => {
      if (!base) return
      if (debounceRef.current) clearTimeout(debounceRef.current)
      debounceRef.current = setTimeout(() => {
        abortRef.current?.abort()
        const controller = new AbortController()
        abortRef.current = controller
        predictCar(carAt(mileage, regYear, s), controller.signal)
          .then((r) => {
            setResult(r)
            setServerKm(mileage)
          })
          .catch(() => {})
        predictCurve(carAt(mileage, regYear, s), curveKm(mileage), controller.signal)
          .then((r) => setCurve(r.points))
          .catch(() => {})
        predictCar(carAt(mileage, regYear - 1, s), controller.signal)
          .then((r) => setOlderPrice(r.predicted_price))
          .catch(() => {})
      }, 200)
    },
    [base, carAt, spec]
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

  const generations = generationsForVariant(line, variant)
  const generationCode = spec.generation || ownGeneration
  const generation = generations.find((g) => g.code === generationCode) ?? null
  // the stepper stays inside this generation and engine; anything else is a different car
  const years = yearsFor(variant, generation, spec.engine)
  const olderYear = years.filter((y) => y < year).at(-1)
  const newerYear = years.find((y) => y > year)
  const engines = enginesForYear(variant, String(year), generationCode)
  const isOwnCar = spec.engine === (base.engine ?? "") && generationCode === (base.generation || ownGeneration) && year === base.year && km === base.mileage

  function onYear(next: number) {
    setYear(next)
    queryModel(km, next)
  }

  function switchGeneration(code: string) {
    const target = generations.find((g) => g.code === code) ?? null
    const offered = variant?.engines.filter((e) => !e.gens?.length || e.gens.includes(code)) ?? []
    const next: Spec = {
      generation: code,
      // an engine that generation never had can't come along; the fuel only if it had that fuel at all
      engine: offered.some((e) => e.label === spec.engine) ? spec.engine : "",
      fuel_type: !offered.length || offered.some((e) => e.fuel === spec.fuel_type) ? spec.fuel_type : "",
    }
    const nextYear = closest(yearsFor(variant, target, next.engine), year)
    setSpec(next)
    setYear(nextYear)
    queryModel(km, nextYear, next)
  }

  function pickEngine(label: string) {
    const engine = engines.find((e) => e.label === label)
    const next: Spec = { ...spec, engine: label, fuel_type: engine?.fuel ?? spec.fuel_type }
    setSpec(next)
    queryModel(km, year, next)
  }

  function backToOwnCar() {
    const own: Spec = { generation: base?.generation ?? "", engine: base?.engine ?? "", fuel_type: base?.fuel_type ?? "" }
    const ownKm = base?.mileage ?? km
    const ownYear = base?.year ?? year
    setSpec(own)
    setKm(ownKm)
    setYear(ownYear)
    queryModel(ownKm, ownYear, own)
  }

  const carName = `${base.manufacturer} ${base.variant && base.variant !== base.model ? base.variant : base.model}`
  const specs = [
    generationCode ? `${base.model} ${generationCode}` : null,
    `${num(km)} km`,
    spec.engine || (spec.fuel_type ? FUEL[spec.fuel_type] ?? spec.fuel_type : null),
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
          {line ? <CarSilhouette kind={kindForSegment(line.segment)} className="hidden w-28 shrink-0 text-ink3 sm:block" /> : null}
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
              {/* entry price first (user, 2026-12-05): what a buyer thinks in ("RS 5s start at about 38k"), then the
                  typical price and the middle half, then the five bands */}
              <p className="text-sm text-ink3">
                Entry price{result.market_year ? ` (${result.market_year} market prices)` : ""}
              </p>
              <p className="font-display mt-1 flex items-baseline text-5xl font-bold md:text-6xl">
                <span aria-hidden="true">€</span>
                <Odometer value={low} />
              </p>
              <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-[15px]">
                <dt className="text-ink2">Typical</dt>
                <dd className="font-semibold tabular-nums">{eur(price)}</dd>
                <dt className="text-ink2">Most ask</dt>
                <dd className="font-semibold tabular-nums">{eur(typicalLow)} – {eur(typicalHigh)}</dd>
              </dl>

              <PriceBands
                edges={{ low, typicalLow, typicalHigh, high }}
                marker={asking !== null && deal ? { value: asking, label: "This car" } : { value: price, label: "Typical" }}
              />

              <p className="mt-3 text-sm leading-6 text-ink2">
                Under {eur(low)} is the cheapest one in ten: often more km, damage or a missing history, so check why.
                Well-optioned, low-km cars ask up to {eur(high)}.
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
                      {deal.difference_pct >= 0 ? "above" : "below"} the typical price. {deal.note}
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
                      <button type="button" aria-label="Older year" disabled={olderYear === undefined} onClick={() => olderYear !== undefined && onYear(olderYear)}>
                        −
                      </button>
                      <span className="stepper-val">{year}</span>
                      <button type="button" aria-label="Newer year" disabled={newerYear === undefined} onClick={() => newerYear !== undefined && onYear(newerYear)}>
                        +
                      </button>
                    </div>
                  </div>
                </div>

                {years.length ? (
                  <p className="mt-2 text-xs leading-5 text-ink3 md:text-right">
                    {generationCode ? `The ${base.model} ${generationCode}` : `The ${base.model}`}
                    {spec.engine ? " with this engine" : ""} was sold from {years[0]} to {years.at(-1)}.
                    {generations.length > 1 ? " For other years, switch generation below." : ""}
                  </p>
                ) : null}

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

            {generations.length > 1 ? (
              <Section
                title="Try another generation"
                kicker={`See what the same ${base.model} costs from a different generation. Each one had its own engines.`}
              >
                <div className="rounded-xl border border-line bg-panel p-4 md:p-5">
                  <div className="flex flex-wrap gap-2">
                    {generations.map((g) => (
                      <button key={g.code} type="button" aria-pressed={g.code === generationCode} onClick={() => switchGeneration(g.code)} className={chip(g.code === generationCode)}>
                        {base.model} {g.code}
                        <span className="ml-2 text-xs font-normal opacity-70">
                          {g.from}–{g.to ?? "today"}
                        </span>
                      </button>
                    ))}
                  </div>

                  <div className="mt-4 max-w-md">
                    <FormSelect
                      label={`Engine in a ${year} ${base.model} ${generationCode}`}
                      name="whatif-engine"
                      value={engines.some((e) => e.label === spec.engine) ? spec.engine : ""}
                      options={engines.map((e) => e.label)}
                      placeholder={engines.length ? "Not specified" : "No engine data for this year"}
                      onChange={(_, label) => pickEngine(label)}
                      disabled={engines.length === 0}
                    />
                    {!spec.engine && base.engine && !engines.some((e) => e.label === base.engine) ? (
                      <p className="mt-2 text-xs leading-5 text-ink3">
                        The {base.engine} wasn&apos;t offered in this generation, so pick one of its engines. Until
                        then, the price doesn&apos;t count on any particular engine.
                      </p>
                    ) : null}
                  </div>

                  {!isOwnCar ? (
                    <button type="button" onClick={backToOwnCar} className="mt-4 text-sm font-medium text-accent underline-offset-4 hover:underline">
                      Back to my car
                    </button>
                  ) : null}
                </div>
              </Section>
            ) : null}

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
