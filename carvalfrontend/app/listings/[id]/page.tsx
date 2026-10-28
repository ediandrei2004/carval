import type { Metadata } from "next"
import Link from "next/link"
import { notFound } from "next/navigation"
import CarSilhouette, { kindForSegment } from "../../../components/CarSilhouette"
import DepreciationCurve from "../../../components/DepreciationCurve"
import { COUNTRY, DRIVE, FUEL, Listing, name, PriceScale, Verdict } from "../../../components/ListingParts"
import PriceDrivers from "../../../components/PriceDrivers"
import Topbar from "../../../components/Topbar"
import pagesJson from "../../../data/listings.json"
import type { CurvePoint, Driver } from "../../../lib/api"
import { interpolate } from "../../../lib/curve"
import { eur, eurK, num } from "../../../lib/format"

// One page per listing: the car, our verdict on its price, and everything around it. All numbers
// come from data/listings.json, built from the real listings and the live model by
// CARValML/scripts/build_home_data.py.

type Gen = { code: string; from: number; to: number | null; facelift: number | null; note: string | null; current: boolean }
type Similar = Pick<Listing, "id" | "make" | "model" | "generation" | "segment" | "year" | "mileage" | "fuel" | "gearbox" |
  "hp" | "price" | "fair_price" | "verdict" | "difference" | "country">
type Page = Listing & {
  version: string
  body_type: string | null
  age: number
  listing_year: number
  baseline: number
  drivers_all: Driver[]
  curve: CurvePoint[]
  market: { listings: number; by_age: { age: number; median: number; n: number }[] }
  generations: Gen[]
  similar: Similar[]
  photos: string[]
}

const PAGES = pagesJson as unknown as Record<string, Page>
/** "an A5", "an F5", "a Golf": car names are read letter by letter */
function article(word: string) {
  return /^([aeiou]|[AEFHILMNORSX](?![a-z]))/.test(word) ? "an" : "a"
}

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

export function generateStaticParams() {
  return Object.keys(PAGES).map((id) => ({ id }))
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const p = PAGES[(await params).id]
  return p ? { title: `${p.year} ${name(p)} · CarVal`, description: `Asking ${eur(p.price)}, our fair price ${eur(p.fair_price)}.` } : {}
}

function Section({ title, kicker, children }: { title: string; kicker?: string; children: React.ReactNode }) {
  return (
    <section className="border-t border-line pt-8">
      <h2 className="font-display text-2xl font-bold tracking-tight md:text-3xl">{title}</h2>
      {kicker ? <p className="mt-1 text-ink2">{kicker}</p> : null}
      <div className="mt-6">{children}</div>
    </section>
  )
}

function Gallery({ p }: { p: Page }) {
  const tiles = [1, 2, 3, 4]
  const one = (src: string | undefined, alt: string) =>
    src ? (
      // eslint-disable-next-line @next/next/no-img-element -- static demo photos
      <img src={src} alt={alt} className="h-full w-full object-cover" draggable={false} />
    ) : (
      <div className="grid h-full w-full place-items-center bg-panel2">
        <div className="text-center">
          <CarSilhouette kind={kindForSegment(p.segment)} className="mx-auto w-20 text-ink3" />
          <p className="mt-2 text-[11px] text-ink3">More photos soon</p>
        </div>
      </div>
    )
  return (
    <div className="grid gap-1.5 overflow-hidden rounded-2xl md:aspect-[3.2/1] md:grid-cols-[3fr_1fr_1fr] md:grid-rows-2">
      <div className="aspect-[16/9] md:row-span-2 md:aspect-auto">{one(p.photos[0], `${p.year} ${name(p)}`)}</div>
      <div className="grid grid-cols-4 gap-1.5 md:contents">
        {tiles.map((i) => (
          <div key={i} className="aspect-[4/3] md:aspect-auto">
            {one(p.photos[i], `${name(p)}, photo ${i + 1}`)}
          </div>
        ))}
      </div>
    </div>
  )
}

function Highlights({ p }: { p: Page }) {
  const reg = p.reg_month ? `${MONTHS[p.reg_month - 1]} ${p.year}` : String(p.year)
  const items: [string, string][] = [
    ["Mileage", `${num(p.mileage)} km`],
    ["First registered", reg],
    ["Engine", `${p.liters.toFixed(1)} ${(FUEL[p.fuel] ?? p.fuel).toLowerCase()}`],
    ["Power", `${p.hp} hp`],
    ["Gearbox", p.gearbox],
    ["Drive", p.drivetrain ? DRIVE[p.drivetrain] ?? p.drivetrain : "Not stated"],
  ]
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      {items.map(([k, v]) => (
        <div key={k} className="rounded-xl border border-line bg-panel px-4 py-3">
          <p className="text-xs text-ink3">{k}</p>
          <p className="mt-0.5 font-semibold">{v}</p>
        </div>
      ))}
    </div>
  )
}

function VerdictCard({ p }: { p: Page }) {
  const diff = p.price - p.fair_price
  const line =
    Math.abs(diff) < 300
      ? "Asking almost exactly what cars like this go for."
      : diff > 0
        ? `${eur(diff)} above our fair price${p.price <= p.high ? ", still inside the usual range for cars like this" : ", and above the usual range"}.`
        : `${eur(-diff)} below our fair price${p.price >= p.low ? "" : ", cheaper than almost all cars like it"}.`
  return (
    <aside className="rounded-2xl border border-line bg-panel p-6 lg:sticky lg:top-20">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs text-ink3">Asking price</p>
          <p className="font-display text-4xl font-bold tabular-nums">{eur(p.price)}</p>
        </div>
        <Verdict v={p.verdict} />
      </div>
      <PriceScale l={p} />
      <p className="mt-3 text-sm leading-6 text-ink2">{line}</p>
      <p className="mt-2 text-xs leading-5 text-ink3">
        Compared with {num(p.comparable)} similar listings. Eight in ten of them ask between {eur(p.low)} and{" "}
        {eur(p.high)}.
      </p>
      <div className="mt-6 grid gap-2">
        <Link href={`/valuation?make=${encodeURIComponent(p.make)}&model=${encodeURIComponent(p.model)}`} className="btn-primary text-center">
          Value a car like this
        </Link>
        <Link href="/valuation" className="btn-ghost text-center">
          Value your own car
        </Link>
      </div>
      <p className="mt-5 border-t border-line pt-4 text-xs leading-5 text-ink3">
        Our fair price is what sellers in Western Europe ask for cars like this one. Private sales and other markets
        often land lower.
      </p>
    </aside>
  )
}

function MileageSection({ p }: { p: Page }) {
  const here = interpolate(p.curve, p.mileage)
  const at = (km: number) => interpolate(p.curve, km)
  const later = [p.mileage + 20_000, p.mileage + 50_000, 200_000].filter((km, i, a) => km <= 300_000 && a.indexOf(km) === i && km > p.mileage)
  return (
    <Section title="What more kilometres do to it" kicker="Our price for this exact car at other mileages. It only goes down as kilometres go up.">
      <div className="rounded-xl border border-line bg-panel p-4">
        <DepreciationCurve points={p.curve} currentKm={p.mileage} currentPrice={here} />
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {later.map((km) => (
          <div key={km} className="rounded-xl border border-line bg-panel px-4 py-3">
            <p className="text-xs text-ink3">At {num(km)} km</p>
            <p className="font-display text-2xl font-bold tabular-nums">{eur(Math.round(at(km) / 100) * 100)}</p>
            <p className="text-xs text-ink3">{eur(Math.round((here - at(km)) / 100) * 100)} less than today</p>
          </div>
        ))}
      </div>
    </Section>
  )
}

function MarketByAge({ p }: { p: Page }) {
  const rows = p.market.by_age
  const max = Math.max(...rows.map((r) => r.median))
  return (
    <Section
      title={`What ${p.make} ${p.model}s ask at each age`}
      kicker={`Median asking price by age, from ${num(p.market.listings)} listings of this model and version. This car is ${p.age} years old.`}
    >
      <div className="rounded-xl border border-line bg-panel p-5">
        <div className="flex h-48 items-end gap-1.5">
          {rows.map((r) => {
            const mine = r.age === p.age
            return (
              <div key={r.age} className="flex h-full min-w-0 flex-1 flex-col items-center justify-end" title={`${r.age} years: ${eur(r.median)} (${num(r.n)} listings)`}>
                <span className={`mb-1 text-[10px] tabular-nums ${mine ? "font-semibold text-accent" : "text-ink3"}`}>{eurK(r.median)}</span>
                <div
                  className={`w-full rounded-t-md ${mine ? "bg-accent" : "bg-ink3/40"}`}
                  style={{ height: `${(r.median / max) * 100}%` }}
                />
              </div>
            )
          })}
        </div>
        <div className="mt-2 flex gap-1.5">
          {rows.map((r) => (
            <span key={r.age} className={`min-w-0 flex-1 text-center text-[11px] ${r.age === p.age ? "font-semibold text-accent" : "text-ink3"}`}>
              {r.age === 0 ? "new" : r.age}
            </span>
          ))}
        </div>
        <p className="mt-1 text-center text-xs text-ink3">years old</p>
      </div>
    </Section>
  )
}

function GenerationStory({ p }: { p: Page }) {
  const gens = p.generations
  if (!gens.length) return null
  const start = Math.min(...gens.map((g) => g.from))
  const end = Math.max(p.listing_year, ...gens.map((g) => g.to ?? p.listing_year))
  const span = end - start + 1
  const pos = (y: number) => `${((y - start) / span) * 100}%`
  const current = gens.find((g) => g.current)
  return (
    <Section
      title={`The ${p.model} story`}
      kicker={current ? `This car is ${article(p.model)} ${p.model} ${current.code}${current.facelift && p.year >= current.facelift ? ", built after the facelift" : ""}.` : undefined}
    >
      <div className="rounded-xl border border-line bg-panel p-5">
        <div className="relative h-20">
          {gens.map((g) => (
            <div
              key={g.code}
              className={`absolute top-6 h-8 rounded-md border ${g.current ? "border-accent bg-accent/20" : "border-line bg-panel2"}`}
              style={{ left: pos(g.from), width: `calc(${(((g.to ?? end) - g.from + 1) / span) * 100}% - 4px)` }}
              title={`${g.code}: ${g.from}–${g.to ?? "today"}`}
            >
              <span className={`absolute left-2 top-1/2 -translate-y-1/2 text-sm font-semibold ${g.current ? "text-accent" : "text-ink2"}`}>
                {g.code}
              </span>
              {g.facelift ? (
                <span className="absolute -bottom-5 -translate-x-1/2 text-[10px] text-ink3" style={{ left: `${((g.facelift - g.from) / ((g.to ?? end) - g.from + 1)) * 100}%` }}>
                  facelift
                </span>
              ) : null}
            </div>
          ))}
          {/* this car */}
          <div className="absolute top-0 -translate-x-1/2 text-center" style={{ left: `calc(${pos(p.year)} + ${100 / span / 2}%)` }}>
            <p className="text-[11px] font-semibold text-accent">this car</p>
            <div className="mx-auto h-16 w-0.5 bg-accent" />
          </div>
        </div>
        <div className="relative mt-3 h-4 text-[11px] text-ink3">
          {gens.map((g) => (
            <span key={g.code} className="absolute" style={{ left: pos(g.from) }}>
              {g.from}
            </span>
          ))}
          <span className="absolute right-0">{end}</span>
        </div>
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {gens.map((g) => (
          <div key={g.code} className={`rounded-xl border px-4 py-3 ${g.current ? "border-accent" : "border-line"} bg-panel`}>
            <p className="font-semibold">
              {p.model} {g.code}
            </p>
            <p className="text-sm text-ink2">
              {g.from}–{g.to ?? "today"}
              {g.facelift ? ` · facelift ${g.facelift}` : ""}
            </p>
            {g.note ? <p className="mt-1 text-xs text-ink3">{g.note}</p> : null}
          </div>
        ))}
      </div>
    </Section>
  )
}

function SpecSheet({ p }: { p: Page }) {
  const rows: [string, string | null][] = [
    ["Make", p.make],
    ["Model", p.model],
    ["Generation", p.generation],
    ["First registered", p.reg_month ? `${String(p.reg_month).padStart(2, "0")}/${p.year}` : String(p.year)],
    ["Mileage", `${num(p.mileage)} km`],
    ["Fuel", FUEL[p.fuel] ?? p.fuel],
    ["Engine", `${p.liters.toFixed(1)} litres`],
    ["Power", `${p.hp} hp (${Math.round(p.hp * 0.7355)} kW)`],
    ["Gearbox", p.gearbox],
    ["Drive", p.drivetrain ? DRIVE[p.drivetrain] ?? p.drivetrain : null],
    ["Body", p.body_type],
    ["Colour", p.colour],
    ["Interior", p.interior],
    ["Listed in", p.country ? COUNTRY[p.country] ?? p.country : null],
  ]
  return (
    <Section title="Full specification">
      <dl className="grid overflow-hidden rounded-xl border border-line sm:grid-cols-2">
        {rows
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k} className="flex justify-between gap-4 border-b border-line bg-panel px-4 py-3 text-sm sm:odd:border-r">
              <dt className="text-ink3">{k}</dt>
              <dd className="text-right font-medium">{v}</dd>
            </div>
          ))}
      </dl>
    </Section>
  )
}

function SimilarCars({ p }: { p: Page }) {
  if (!p.similar.length) return null
  return (
    <Section title="Similar cars for sale" kicker="The closest real listings in year, mileage and power, each with our verdict.">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {p.similar.map((s) => (
          <div key={s.id} className="rounded-xl border border-line bg-panel p-4">
            <div className="flex items-start justify-between gap-3">
              <CarSilhouette kind={kindForSegment(s.segment)} className="w-20 text-ink3" />
              <Verdict v={s.verdict} />
            </div>
            <p className="mt-3 font-semibold">
              {s.year} {s.make} {s.model}
            </p>
            <p className="text-sm text-ink3">
              {num(s.mileage)} km · {s.hp} hp · {s.gearbox}
              {s.country ? ` · ${COUNTRY[s.country] ?? s.country}` : ""}
            </p>
            <div className="mt-3 flex items-end justify-between">
              <p className="font-display text-2xl font-bold tabular-nums">{eur(s.price)}</p>
              <p className="text-xs text-ink3">fair {eur(s.fair_price)}</p>
            </div>
          </div>
        ))}
      </div>
    </Section>
  )
}

export default async function ListingPage({ params }: { params: Promise<{ id: string }> }) {
  const p = PAGES[(await params).id]
  if (!p) notFound()
  const total = p.baseline + p.drivers_all.reduce((s, d) => s + d.effect_eur, 0)

  return (
    <main className="min-h-screen text-ink">
      <Topbar />
      <div className="mx-auto max-w-[1360px] px-4 pb-20 pt-5 md:px-8">
        <nav className="mb-4 text-sm text-ink3" aria-label="Breadcrumb">
          <Link href="/" className="hover:text-ink">
            Home
          </Link>{" "}
          / <span>{p.make}</span> / <span className="text-ink2">{p.model}</span>
        </nav>

        <Gallery p={p} />

        <header className="mt-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-3xl font-bold tracking-tight md:text-5xl">
              {p.year} {name(p)}
            </h1>
            <p className="mt-2 text-ink2">
              {[p.generation, p.country ? `Listed in ${COUNTRY[p.country] ?? p.country}` : null].filter(Boolean).join(" · ")}
            </p>
          </div>
        </header>

        <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
          <div className="space-y-10">
            <Highlights p={p} />
            <Section title="Why it's priced like this" kicker="Starting from the average car in our data, what each part of this car adds or takes away.">
              <PriceDrivers baseline={p.baseline} price={total} drivers={p.drivers_all} />
            </Section>
            <MileageSection p={p} />
            <MarketByAge p={p} />
            <GenerationStory p={p} />
            <SpecSheet p={p} />
            <Section title="From the seller" kicker="The version text exactly as listed.">
              <blockquote className="rounded-xl border border-line bg-panel px-5 py-4 text-lg italic text-ink2">
                &ldquo;{p.version}&rdquo;
              </blockquote>
              <p className="mt-2 text-xs text-ink3">Listing from AutoScout24, {p.listing_year}.</p>
            </Section>
            <SimilarCars p={p} />
          </div>
          <div>
            <VerdictCard p={p} />
          </div>
        </div>
      </div>
    </main>
  )
}
