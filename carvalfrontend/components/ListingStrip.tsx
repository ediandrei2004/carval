"use client"

import Link from "next/link"
import { useEffect, useRef, useState } from "react"
import { eur, eurK, num } from "../lib/format"
import CarSilhouette, { kindForSegment } from "./CarSilhouette"

// The home page's moving strip of listings. Hovering a card (tapping on a phone, focusing it with
// the keyboard) stops the strip and opens a larger window over it with the full story: photo,
// specs, our fair price against the asking price, and what drives that price. It closes with ✕,
// Escape, or when the mouse leaves both the card and the window.

export type StripListing = {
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

const FUEL: Record<string, string> = {
  Gasoline: "Petrol",
  Diesel: "Diesel",
  Electric: "Electric",
  "Electric/Gasoline": "Petrol hybrid",
  "Electric/Diesel": "Diesel hybrid",
  LPG: "LPG",
}
const DRIVE: Record<string, string> = { "4WD": "All-wheel drive", "Front Wheel Drive": "Front-wheel drive", "Rear Wheel Drive": "Rear-wheel drive" }
const COUNTRY: Record<string, string> = {
  DE: "Germany", IT: "Italy", NL: "Netherlands", BE: "Belgium", AT: "Austria", ES: "Spain", FR: "France", LU: "Luxembourg",
}
const PANEL_W = 460
const CLOSE_DELAY = 140 // ms: time to move the mouse from the card into the window

function name(l: StripListing) {
  return l.title ?? `${l.make} ${l.model}`
}

function Verdict({ v }: { v: string }) {
  if (v === "good deal")
    return <span className="rounded-full bg-accent/15 px-2.5 py-0.5 text-xs font-semibold text-accent">Good deal</span>
  if (v === "fair")
    return <span className="rounded-full bg-panel2 px-2.5 py-0.5 text-xs font-semibold text-ink2">Fair price</span>
  return <span className="rounded-full border border-line px-2.5 py-0.5 text-xs font-semibold text-ink3">Above market</span>
}

function Picture({ l, className }: { l: StripListing; className: string }) {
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

/** The usual range as a bar, with the asking price and our fair price marked on it. */
function PriceScale({ l }: { l: StripListing }) {
  const lo = Math.min(l.low, l.price) * 0.97
  const hi = Math.max(l.high, l.price) * 1.03
  const pos = (v: number) => ((v - lo) / (hi - lo)) * 100
  const at = (v: number) => `${pos(v)}%`
  // labels centred on a mark, but kept clear of the range-end numbers at the edges
  const label = (v: number) => `${Math.min(80, Math.max(20, pos(v)))}%`
  return (
    <div className="mt-4">
      {/* our fair price, written right above its own mark on the bar */}
      <div className="relative h-11">
        <div className="absolute bottom-0 -translate-x-1/2 text-center" style={{ left: label(l.fair_price) }}>
          <p className="text-xs text-ink3">Our fair price</p>
          <p className="font-display text-xl font-bold leading-tight tabular-nums">{eur(l.fair_price)}</p>
        </div>
      </div>
      <div className="relative mt-1.5 h-2.5 rounded-full bg-panel2">
        <div className="absolute inset-y-0 rounded-full bg-accent/20" style={{ left: at(l.low), right: `calc(100% - ${at(l.high)})` }} />
        <div className="absolute inset-y-0 rounded-full bg-accent/45" style={{ left: at(l.typical_low), right: `calc(100% - ${at(l.typical_high)})` }} />
        <div className="absolute -top-1.5 h-[22px] w-0.5 -translate-x-1/2 bg-ink" style={{ left: at(l.fair_price) }} />
        <div
          className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-panel bg-ink"
          style={{ left: at(l.price) }}
        />
      </div>
      {/* the asking price dot names itself; the ends show the usual range */}
      <div className="relative mt-1.5 h-5 text-sm tabular-nums">
        <span className="absolute left-0 text-ink2">{eurK(l.low)}</span>
        <span className="absolute -translate-x-1/2 text-xs text-ink3" style={{ left: label(l.price) }}>
          asking
        </span>
        <span className="absolute right-0 text-ink2">{eurK(l.high)}</span>
      </div>
    </div>
  )
}

function Card({ l, onOpen, onLeave }: {
  l: StripListing
  onOpen: (el: HTMLElement) => void
  onLeave: () => void
}) {
  return (
    <button
      type="button"
      onMouseEnter={(e) => onOpen(e.currentTarget)}
      onMouseLeave={onLeave}
      onClick={(e) => onOpen(e.currentTarget)} // tap on a phone, Enter on a keyboard
      className="w-64 shrink-0 overflow-hidden rounded-xl border border-line bg-panel text-left transition hover:border-ink3 focus-visible:outline-2 focus-visible:outline-accent"
      aria-label={`${l.year} ${name(l)}, ${eur(l.price)}: show details`}
    >
      <Picture l={l} className="h-36 w-full" />
      <div className="p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-semibold leading-snug">
            {l.year} {l.make} {l.model}
          </h3>
          <Verdict v={l.verdict} />
        </div>
        <p className="mt-1 text-sm text-ink3">
          {FUEL[l.fuel] ?? l.fuel} · {l.hp} hp · {num(l.mileage)} km
        </p>
        <p className="font-display mt-2 text-2xl font-bold tabular-nums">{eur(l.price)}</p>
      </div>
    </button>
  )
}

function Window({ l, style, onEnter, onLeave, onClose }: {
  l: StripListing
  style: React.CSSProperties
  onEnter: () => void
  onLeave: () => void
  onClose: () => void
}) {
  const diff = l.price - l.fair_price
  const reg = l.reg_month ? `${String(l.reg_month).padStart(2, "0")}/${l.year}` : String(l.year)
  const specs: [string, string][] = [
    ["First registered", reg],
    ["Mileage", `${num(l.mileage)} km`],
    ["Engine", `${l.liters.toFixed(1)} ${(FUEL[l.fuel] ?? l.fuel).toLowerCase()}, ${l.hp} hp`],
    ["Gearbox", l.gearbox],
    ...(l.drivetrain ? [["Drive", DRIVE[l.drivetrain] ?? l.drivetrain] as [string, string]] : []),
    ...(l.colour ? [["Colour", l.interior ? `${l.colour}, ${l.interior.toLowerCase()} inside` : l.colour] as [string, string]] : []),
  ]
  return (
    <div
      role="dialog"
      aria-label={`${l.year} ${name(l)}`}
      onMouseEnter={onEnter}
      onMouseLeave={onLeave}
      style={style}
      className="listing-window absolute z-30 overflow-hidden rounded-2xl border border-line bg-panel shadow-2xl"
    >
      <div className="relative">
        <Picture l={l} className="aspect-[16/10] w-full" />
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="absolute right-3 top-3 grid h-8 w-8 place-items-center rounded-full bg-ground/80 text-ink backdrop-blur transition hover:bg-ground"
        >
          ✕
        </button>
      </div>

      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold leading-snug">
              {l.year} {name(l)}
            </h3>
            <p className="text-sm text-ink3">
              {[l.generation, l.country ? COUNTRY[l.country] ?? l.country : null].filter(Boolean).join(" · ")}
            </p>
          </div>
          {/* the seller's price: top right, next to what the car is */}
          <div className="shrink-0 text-right">
            <p className="text-xs text-ink3">Asking price</p>
            <p className="font-display text-3xl font-bold leading-tight tabular-nums">{eur(l.price)}</p>
            <div className="mt-1">
              <Verdict v={l.verdict} />
            </div>
          </div>
        </div>

        <PriceScale l={l} />
        <p className="mt-2 text-sm leading-6 text-ink2">
          {Math.abs(diff) < 300
            ? "Asking almost exactly what cars like this go for."
            : diff > 0
              ? `${eur(diff)} above our fair price${l.price <= l.high ? ", still inside the usual range for cars like this" : ", and above the usual range"}.`
              : `${eur(-diff)} below our fair price.`}{" "}
          <span className="text-ink3">Compared with {num(l.comparable)} similar listings.</span>
        </p>

        <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-2 border-t border-line pt-4 text-sm">
          {specs.map(([k, v]) => (
            <div key={k}>
              <dt className="text-xs text-ink3">{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>

        <div className="mt-4 border-t border-line pt-4">
          <p className="text-xs text-ink3">What moves its price, compared with the average car in our data</p>
          <ul className="mt-2 space-y-1 text-sm">
            {l.drivers.map((d) => (
              <li key={d.factor} className="flex justify-between gap-3">
                <span className="text-ink2">
                  {d.factor} <span className="text-ink3">· {d.detail}</span>
                </span>
                <span className={`tabular-nums font-semibold ${d.eur >= 0 ? "text-accent" : "text-ink3"}`}>
                  {d.eur >= 0 ? "+" : "−"}
                  {eurK(Math.abs(d.eur))}
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Link href={`/valuation?make=${encodeURIComponent(l.make)}&model=${encodeURIComponent(l.model)}`} className="btn-primary !px-4 !py-2 !text-sm">
            Value a car like this
          </Link>
          <span className="text-xs text-ink3">Full listing pages are coming soon.</span>
        </div>
      </div>
    </div>
  )
}

export default function ListingStrip({ listings, repeat = 1 }: { listings: StripListing[]; repeat?: number }) {
  const wrap = useRef<HTMLDivElement>(null)
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [open, setOpen] = useState<{ l: StripListing; left: number; top: number; width: number } | null>(null)

  // one copy of the cards = the listings, repeated so even a single demo listing fills the strip
  const copy = Array.from({ length: repeat }, () => listings).flat()

  const cancelClose = () => {
    if (closeTimer.current) clearTimeout(closeTimer.current)
    closeTimer.current = null
  }
  const close = () => {
    cancelClose()
    setOpen(null)
  }
  const closeSoon = () => {
    cancelClose()
    closeTimer.current = setTimeout(() => setOpen(null), CLOSE_DELAY)
  }

  const openFor = (l: StripListing) => (card: HTMLElement) => {
    cancelClose()
    const box = wrap.current?.getBoundingClientRect()
    const r = card.getBoundingClientRect()
    if (!box) return
    const width = Math.min(PANEL_W, box.width - 16)
    const center = r.left - box.left + r.width / 2
    const left = Math.max(8, Math.min(center - width / 2, box.width - width - 8))
    setOpen({ l, left, top: r.top - box.top - 24, width })
  }

  const isOpen = open !== null
  useEffect(() => {
    if (!isOpen) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(null)
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [isOpen])

  // no close timer left running after the strip unmounts
  useEffect(() => () => {
    if (closeTimer.current) clearTimeout(closeTimer.current)
  }, [])

  const cards = (keyPrefix: string) =>
    copy.map((l, i) => (
      <Card
        key={`${keyPrefix}${i}`}
        l={l}
        onOpen={openFor(l)}
        onLeave={closeSoon}
      />
    ))

  return (
    <div ref={wrap} className="relative">
      <div
        className={`marquee ${open ? "is-paused" : ""}`}
        style={{ "--marquee-duration": `${copy.length * 6}s` } as React.CSSProperties}
      >
        <div className="marquee-track px-4 py-2">
          {cards("a")}
          {/* the second copy makes the loop seamless; hidden from screen readers and when motion is off */}
          <div className="marquee-copy flex gap-4" aria-hidden="true" inert>
            {cards("b")}
          </div>
        </div>
      </div>

      {open ? (
        <Window
          l={open.l}
          style={{ left: open.left, top: open.top, width: open.width }}
          onEnter={cancelClose}
          onLeave={closeSoon}
          onClose={close}
        />
      ) : null}
    </div>
  )
}
