"use client"

import Link from "next/link"
import { useCallback, useEffect, useRef, useState } from "react"
import Topbar from "../../../components/Topbar"
import Odometer from "../../../components/Odometer"
import DepreciationCurve, { interpolate } from "../../../components/DepreciationCurve"
import PriceDrivers from "../../../components/PriceDrivers"
import {
  CurvePoint,
  PredictionRequest,
  PredictionResponse,
  predictCar,
  predictCurve,
} from "../../../lib/api"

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

function fmt(n: number) {
  return Math.round(n).toLocaleString("en-US")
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
  const [rangeIn, setRangeIn] = useState(false)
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

  // fetch curve + year-over-year price whenever the registration year changes
  useEffect(() => {
    if (!base) return
    const controller = new AbortController()

    predictCurve(carAt(0, year), CURVE_MILEAGES, controller.signal)
      .then((r) => setCurve(r.points))
      .catch(() => {})

    predictCar(carAt(km, year - 1), controller.signal)
      .then((r) => setOlderPrice(r.predicted_price))
      .catch(() => {})

    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [base, year])

  useEffect(() => {
    const t = setTimeout(() => setRangeIn(true), 50)
    return () => clearTimeout(t)
  }, [])

  // debounced exact prediction; the curve gives instant feedback in between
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
        <section className="flex min-h-[70vh] items-center px-5 lg:px-12">
          <div className="mx-auto max-w-2xl text-center">
            <p className="eyebrow justify-center">No valuation loaded</p>
            <h1 className="font-display mt-5 text-[clamp(36px,5vw,64px)] font-bold leading-tight">
              START FROM THE FORM.
            </h1>
            <p className="mt-5 leading-8 text-ink2">
              The cockpit needs a submitted car to display a price, a range,
              and the live curve.
            </p>
            <div className="mt-9">
              <Link href="/valuation" className="btn-primary">
                Go to valuation
              </Link>
            </div>
          </div>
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
  const pos = (v: number) => Math.min(Math.max(((v - low) / (high - low)) * 100, 0), 100)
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

  const perYear = olderPrice !== null ? Math.max(price - olderPrice, 0) : null
  const perMonth = perYear !== null ? perYear / 12 : null
  const perThousandKm =
    curve.length > 0
      ? Math.max((interpolate(curve, km) - interpolate(curve, km + 10000)) / 10, 0)
      : null

  function onSlider(value: number) {
    setKm(value)
    queryModel(value, year)
  }

  function onYear(next: number) {
    const clamped = Math.min(Math.max(next, 2000), 2025)
    setYear(clamped)
    queryModel(km, clamped)
  }

  return (
    <main className="min-h-screen pb-16 text-ink">
      <Topbar />

      {/* ============ COCKPIT ============ */}
      <div className="px-5 lg:px-12">
        <div className="hud grid border border-t-0 border-line bg-panel lg:grid-cols-[minmax(280px,360px)_1fr] xl:grid-cols-[minmax(280px,360px)_1fr_minmax(240px,300px)]">
          <span className="hud-tick tl" />
          <span className="hud-tick tr" />
          <span className="hud-tick bl" />
          <span className="hud-tick br" />

          {/* spec panel */}
          <div className="flex flex-col gap-6 border-b border-line p-7 md:p-9 lg:border-b-0 lg:border-r">
            <div>
              <p className="eyebrow">Your car</p>
              <h1 className="font-display mt-3 text-[clamp(28px,2.4vw,40px)] font-bold leading-[1.05]">
                {base.manufacturer}
                <br />
                {base.variant && base.variant !== base.model ? base.variant : base.model}
              </h1>
              {base.engine ? <p className="mt-2 text-sm text-ink2">{base.engine}</p> : null}
            </div>

            <div className="flex flex-col text-[13.5px]">
              <div className="flex justify-between border-y border-line py-2.5">
                <span className="text-ink3">First registration</span>
                <span className="tabular-nums">{year}</span>
              </div>
              <div className="flex justify-between border-b border-line py-2.5">
                <span className="text-ink3">Mileage</span>
                <span className="tabular-nums">{fmt(km)} km</span>
              </div>
              {base.transmission ? (
                <div className="flex justify-between border-b border-line py-2.5">
                  <span className="text-ink3">Transmission</span>
                  <span>{base.transmission}</span>
                </div>
              ) : null}
              {base.drivetrain ? (
                <div className="flex justify-between border-b border-line py-2.5">
                  <span className="text-ink3">Drivetrain</span>
                  <span>{base.drivetrain}</span>
                </div>
              ) : null}
              {base.fuel_type ? (
                <div className="flex justify-between border-b border-line py-2.5">
                  <span className="text-ink3">Fuel</span>
                  <span>{base.fuel_type}</span>
                </div>
              ) : null}
            </div>

            <div className="mt-auto">
              <Link href="/valuation" className="btn-ghost !px-5 !py-2.5 !text-[13px]">
                Edit details
              </Link>
            </div>
          </div>

          {/* price display */}
          <div className="flex flex-col justify-between gap-7 border-b border-line p-7 md:p-10 lg:border-b-0">
            <div>
              <p className="eyebrow">Estimated market value</p>
              <div className="mt-4 flex flex-wrap items-baseline gap-3 md:gap-5">
                <span className="font-display text-[clamp(20px,1.8vw,30px)] font-semibold text-ink3">
                  EUR
                </span>
                <Odometer
                  value={price}
                  className="text-[clamp(64px,8.5vw,150px)]"
                />
              </div>
              <p className="mt-4 max-w-[52ch] text-sm leading-7 text-ink2">
                {result.support.comparable_listings > 0 ? (
                  <>
                    Based on <strong className="text-ink">{fmt(result.support.comparable_listings)} comparable listings</strong>{" "}
                    (same model and version, within two model years).{" "}
                  </>
                ) : null}
                {result.support.note}
              </p>
            </div>

            <div className="flex flex-col gap-3">
              <div className="flex justify-between">
                <span className="font-display text-[15px] font-semibold tabular-nums text-ink2">
                  EUR {fmt(low)}
                </span>
                <span className="microlabel self-center">8 in 10 similar cars</span>
                <span className="font-display text-[15px] font-semibold tabular-nums text-ink2">
                  EUR {fmt(high)}
                </span>
              </div>
              <div className="rangebar-track">
                <div className={`rangebar-fill ${rangeIn ? "in" : ""}`} />
                <div
                  className="rangebar-typical"
                  style={{ left: `${pos(typicalLow)}%`, width: `${pos(typicalHigh) - pos(typicalLow)}%` }}
                />
                <div className="rangebar-pin" style={{ left: `${pos(price)}%` }} />
                {asking !== null ? (
                  <div className="rangebar-ask" style={{ left: `${pos(asking)}%` }} title={`Asking EUR ${fmt(asking)}`} />
                ) : null}
              </div>
              <p className="text-xs leading-6 text-ink3">
                Typical: EUR {fmt(typicalLow)} – {fmt(typicalHigh)} (the middle half of the market)
                {asking !== null ? ` · white marker = asking price EUR ${fmt(asking)}` : ""}
              </p>
            </div>
          </div>

          {/* telemetry rail */}
          <div className="hidden flex-col xl:flex xl:border-l xl:border-line">
            <div className="p-7 pb-0">
              <p className="eyebrow">Telemetry</p>
            </div>
            <div className="flex flex-1 flex-col">
              <div className="flex flex-1 flex-col justify-center border-b border-line px-7 py-5">
                <p className="font-display text-[clamp(24px,1.9vw,34px)] font-bold tabular-nums text-accent">
                  {perMonth !== null ? `−EUR ${fmt(perMonth)}` : "—"}
                </p>
                <p className="mt-1 text-xs text-ink3">value lost per month, right now</p>
              </div>
              <div className="flex flex-1 flex-col justify-center border-b border-line px-7 py-5">
                <p className="font-display text-[clamp(24px,1.9vw,34px)] font-bold tabular-nums">
                  {perThousandKm !== null ? `−EUR ${fmt(perThousandKm)}` : "—"}
                </p>
                <p className="mt-1 text-xs text-ink3">cost of each 1,000 km you drive</p>
              </div>
              <div className="flex flex-1 flex-col justify-center px-7 py-5">
                <p className="font-display text-[clamp(24px,1.9vw,34px)] font-bold tabular-nums">
                  EUR {fmt(high - low)}
                </p>
                <p className="mt-1 text-xs text-ink3">market range spread</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ============ DEAL CHECK ============ */}
      <div className="px-5 lg:px-12">
        <div className="grid gap-6 border border-t-0 border-line bg-panel p-7 md:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] md:p-10">
          <form onSubmit={checkDeal} className="flex flex-col gap-3">
            <p className="eyebrow">Deal check</p>
            <label htmlFor="asking-price" className="text-sm leading-7 text-ink2">
              Found one for sale? Enter the asking price to see how it compares.
            </label>
            <div className="flex gap-2">
              <input
                id="asking-price"
                inputMode="numeric"
                value={askingText}
                onChange={(e) => setAskingText(e.target.value)}
                placeholder={`e.g. ${fmt(price)}`}
                className="field"
                autoComplete="off"
              />
              <button type="submit" className="btn-primary !px-6 !py-3 shrink-0" disabled={dealLoading || !askingText}>
                {dealLoading ? "Checking…" : "Check"}
              </button>
            </div>
          </form>

          <div className="flex min-w-0 flex-col justify-center border-t border-line pt-6 md:border-l md:border-t-0 md:pl-8 md:pt-0">
            {deal ? (
              <>
                <p
                  className={`font-display text-[clamp(28px,2.6vw,44px)] font-bold uppercase leading-none ${
                    deal.verdict === "good deal" || deal.verdict === "fair" ? "text-ink" : "text-accent"
                  }`}
                >
                  {deal.verdict}
                </p>
                <p className="mt-3 text-[15px] tabular-nums text-ink2">
                  EUR {fmt(asking ?? 0)} is {Math.abs(deal.difference_pct).toFixed(1)}%{" "}
                  {deal.difference_pct >= 0 ? "above" : "below"} the estimate of EUR {fmt(result.predicted_price)}.
                </p>
                <p className="mt-1 text-sm leading-7 text-ink3">{deal.note}</p>
              </>
            ) : (
              <p className="text-sm leading-7 text-ink3">
                Good deal · fair · overpriced, judged against the range of comparable cars, not just the
                single estimate. It updates when you move the mileage or year below.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* ============ WHAT-IF CONSOLE ============ */}
      <div className="px-5 lg:px-12">
        <div className="hud flex flex-col gap-7 border border-t-0 border-line bg-panel p-7 md:p-10">
          <span className="hud-tick bl" />
          <span className="hud-tick br" />

          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <h2 className="font-display text-[clamp(24px,2.4vw,38px)] font-bold">
              Move the odometer. Watch the money.
            </h2>
            <span className="text-[13px] text-ink3">
              Every point on this curve is a real prediction from the model.
            </span>
          </div>

          <div className="grid items-end gap-8 md:grid-cols-[1fr_minmax(200px,260px)] md:gap-14">
            <div>
              <div className="mb-3 flex items-baseline justify-between">
                <span className="microlabel">Mileage</span>
                <output className="font-display text-[clamp(20px,1.7vw,28px)] font-bold tabular-nums">
                  {fmt(km)}
                  <small className="ml-1 text-sm font-normal text-ink3">km</small>
                </output>
              </div>
              <input
                type="range"
                className="cockpit-range"
                min={0}
                max={KM_MAX}
                step={KM_STEP}
                value={km}
                aria-label="Mileage in kilometres"
                style={{ "--pct": `${(km / KM_MAX) * 100}%` } as React.CSSProperties}
                onChange={(e) => onSlider(Number(e.target.value))}
              />
            </div>

            <div>
              <div className="mb-3 flex items-baseline justify-between">
                <span className="microlabel">First registration</span>
              </div>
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

          <DepreciationCurve points={curve} currentKm={km} currentPrice={price} />
        </div>
      </div>

      {/* ============ WAYPOINTS ============ */}
      <div className="px-5 lg:px-12">
        <div className="grid border border-t-0 border-line md:grid-cols-3">
          {WAYPOINTS.map((wkm, i) => {
            const wv = curve.length > 0 ? interpolate(curve, wkm) : null
            const d = wv !== null ? wv - price : null
            return (
              <div
                key={wkm}
                className={`bg-panel p-7 md:p-8 ${i < 2 ? "border-b border-line md:border-b-0 md:border-r" : ""}`}
              >
                <p className="microlabel">at {fmt(wkm)} km</p>
                <p className="font-display mt-2 text-[clamp(28px,2.6vw,42px)] font-bold tabular-nums">
                  {wv !== null ? `EUR ${fmt(wv)}` : "—"}
                </p>
                {d !== null ? (
                  <p className={`mt-1 text-[13px] tabular-nums ${d >= 0 ? "text-ink2" : "text-ink3"}`}>
                    {d >= 0 ? "+" : "−"}EUR {fmt(Math.abs(d))} vs. today
                  </p>
                ) : null}
              </div>
            )
          })}
        </div>
      </div>

      {/* ============ WHY ============ */}
      <div className="px-5 lg:px-12">
        <div className="border border-t-0 border-line bg-panel p-7 md:p-10">
          <p className="eyebrow">Why this estimate</p>
          <p className="mt-3 max-w-[64ch] text-sm leading-7 text-ink3">
            Starting from the average listing in our data, this is how much each factor moved the price
            for this car. The amounts add up exactly to the estimate.
          </p>
          {result.drivers?.length ? (
            <div className="mt-6">
              <PriceDrivers baseline={result.baseline_price} price={result.predicted_price} drivers={result.drivers} />
            </div>
          ) : null}
          <div className="mt-8 grid gap-4 md:grid-cols-2">
            {result.explanations.map((explanation) => (
              <div key={explanation} className="border-l-2 border-accent/50 pl-4">
                <p className="text-[14px] leading-7 text-ink2">{explanation}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </main>
  )
}
