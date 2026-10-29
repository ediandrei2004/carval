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

type Example = Pick<Listing, "id" | "make" | "model" | "segment" | "year" | "mileage" | "fuel" | "gearbox" | "hp" | "liters" |
  "price" | "fair_price" | "verdict" | "difference" | "country"> & { version: string }
type Snapshot = { label: string; listings: number; median: number; km: number; years: [number, number]; low?: number; high?: number }
type Photo = { photo: string; author: string; license: string; license_url: string; source: string }
type Gen = {
  code: string; from: number; to: number | null; facelift: number | null; note: string | null; current: boolean
  photo: Photo | null; market: Snapshot[]; examples: Example[]
}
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
      <div className="mt-4 space-y-4">
        {gens.map((g) => (
          <GenerationCard key={g.code} g={g} model={p.model} segment={p.segment} />
        ))}
      </div>
      <p className="mt-3 text-xs leading-5 text-ink3">
        Each year&apos;s listings are kept apart: the same car is two years older in 2025 than in 2023, so its prices
        are not mixed. Example cars are 2025 listings, judged by our model on today&apos;s market.
      </p>
    </Section>
  )
}

function GenerationPhoto({ g, model, segment }: { g: Gen; model: string; segment: string }) {
  if (!g.photo) {
    return (
      <div className="grid aspect-[16/10] w-full place-items-center rounded-lg bg-panel2">
        <CarSilhouette kind={kindForSegment(segment)} className="w-24 text-ink3" />
      </div>
    )
  }
  return (
    <figure>
      {/* eslint-disable-next-line @next/next/no-img-element -- static, credited Wikimedia Commons photo */}
      <img src={g.photo.photo} alt={`${model} ${g.code}`} className="aspect-[16/10] w-full rounded-lg object-cover" loading="lazy" />
      <figcaption className="mt-1 text-[11px] text-ink3">
        Photo:{" "}
        <a href={g.photo.source} className="underline-offset-2 hover:underline" target="_blank" rel="noreferrer">
          {g.photo.author}
        </a>
        ,{" "}
        <a href={g.photo.license_url} className="underline-offset-2 hover:underline" target="_blank" rel="noreferrer">
          {g.photo.license}
        </a>
        , via Wikimedia Commons
      </figcaption>
    </figure>
  )
}

function GenerationCard({ g, model, segment }: { g: Gen; model: string; segment: string }) {
  return (
    <article className={`grid gap-5 rounded-xl border bg-panel p-4 md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] ${g.current ? "border-accent" : "border-line"}`}>
      <GenerationPhoto g={g} model={model} segment={segment} />
      <div className="min-w-0">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="font-display text-2xl font-bold">
            {model} {g.code}
          </h3>
          {g.current ? <span className="rounded-md bg-accent px-2 py-0.5 text-xs font-semibold text-[var(--on-accent)]">This car</span> : null}
        </div>
        <p className="text-sm text-ink2">
          Built {g.from}–{g.to ?? "today"}
          {g.facelift ? `, facelift in ${g.facelift}` : ""}
          {g.note ? ` · ${g.note}` : ""}
        </p>

        {g.market.length ? (
          <dl className="mt-4 space-y-2">
            {g.market.map((m) => (
              <div key={m.label} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5 border-b border-line pb-2 text-sm">
                <dt className="text-ink3">
                  {m.label} · {num(m.listings)} {m.listings === 1 ? "car" : "cars"}
                </dt>
                <dd className="tabular-nums">
                  <b>{m.low !== undefined && m.high !== undefined ? `${eurK(m.low)}–${eurK(m.high)}` : `around ${eurK(m.median)}`}</b>
                  <span className="text-ink3"> · usually {num(m.km)} km</span>
                </dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="mt-4 text-sm text-ink3">No listings of this generation in our data yet.</p>
        )}

        {g.examples.length ? (
          <div className="mt-4">
            <p className="text-xs text-ink3">For sale in 2025</p>
            <ul className="mt-1.5 space-y-2">
              {g.examples.map((e) => (
                <li key={e.id} className="flex items-center justify-between gap-3 rounded-lg bg-panel2 px-3 py-2">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">
                      {e.year} · {num(e.mileage)} km · {e.liters.toFixed(1)} {(FUEL[e.fuel] ?? e.fuel).toLowerCase()}, {e.hp} hp
                    </p>
                    <p className="truncate text-xs text-ink3">
                      {e.version}
                      {e.country ? ` · ${COUNTRY[e.country] ?? e.country}` : ""}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="font-semibold tabular-nums">{eur(e.price)}</p>
                    <Verdict v={e.verdict} />
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>
    </article>
  )
}

function SpecSheet({ p }: { p: Page }) {
  const rows: [string, string | null][] = [
    ["Make", p.make],
    ["Model", p.model],
    ["Generation", p.generation],
    ["First registered", p.reg_month ? `${MONTHS[p.reg_month - 1]} ${p.year}` : String(p.year)],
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
            <SpecSheet p={p} />
            <Section title="Description" kicker="The seller's version text, exactly as listed.">
              <blockquote className="rounded-xl border border-line bg-panel px-5 py-4 text-lg italic text-ink2">
                &ldquo;{p.version}&rdquo;
              </blockquote>
              <p className="mt-2 text-xs text-ink3">Listing from AutoScout24, {p.listing_year}.</p>
            </Section>
            <Section title="Why it's priced like this" kicker="Starting from the average car in our data, what each part of this car adds or takes away.">
              <PriceDrivers baseline={p.baseline} price={total} drivers={p.drivers_all} />
            </Section>
            <MileageSection p={p} />
            <GenerationStory p={p} />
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
