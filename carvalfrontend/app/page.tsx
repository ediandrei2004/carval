import Link from "next/link"
import CarSilhouette, { kindForSegment } from "../components/CarSilhouette"
import Topbar from "../components/Topbar"
import home from "../data/home.json"
import { eur, eurK, num } from "../lib/format"

// Every number on this page comes from data/home.json, built from the real listings and the
// live model by CARValML/scripts/build_home_data.py.

type Example = (typeof home.examples)[number]
type Popular = (typeof home.popular)[number]
type Kept = (typeof home.retention.best)[number]

const BRANDS = ["Volkswagen", "BMW", "Mercedes-Benz", "Audi", "Skoda", "Opel", "Ford", "Toyota", "Porsche", "Dacia"]

function valuationLink(make: string, model?: string) {
  const q = new URLSearchParams({ make, ...(model ? { model } : {}) })
  return `/valuation?${q.toString()}`
}

function title(e: Example) {
  // "2010 Volkswagen Passat B6": the generation already names the model
  return `${e.year} ${e.make} ${e.generation ?? e.model}`
}

/** Where the estimate sits inside the usual range, drawn as a simple bar. */
function RangeBar({ low, high, price }: { low: number; high: number; price: number }) {
  const span = high - low
  const pos = span > 0 ? ((price - low) / span) * 100 : 50
  return (
    <div className="relative mt-4 h-2 rounded-full bg-panel2" aria-hidden="true">
      <div className="absolute inset-y-0 left-0 right-0 rounded-full bg-accent/25" />
      <div
        className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-panel bg-accent"
        style={{ left: `${Math.min(96, Math.max(4, pos))}%` }}
      />
    </div>
  )
}

function FeaturedCard({ e }: { e: Example }) {
  return (
    <div className="rounded-xl border border-line bg-panel p-6 shadow-sm md:p-8">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm text-ink3">Example valuation</p>
          <p className="mt-1 text-lg font-semibold text-ink">{title(e)}</p>
          <p className="text-sm text-ink2">
            {e.spec} · {num(e.mileage)} km
          </p>
        </div>
        <CarSilhouette kind={kindForSegment(e.segment)} className="w-28 shrink-0 text-ink2" />
      </div>
      <p className="font-display mt-6 text-6xl font-bold tabular-nums">{eur(e.price)}</p>
      <RangeBar low={e.low} high={e.high} price={e.price} />
      <p className="mt-3 text-sm leading-6 text-ink2">
        Most cars like this are listed between <b className="text-ink">{eur(e.low)}</b> and{" "}
        <b className="text-ink">{eur(e.high)}</b>.
      </p>
      <p className="mt-4 border-t border-line pt-4 text-xs text-ink3">
        Based on {num(e.comparable)} comparable listings.
      </p>
    </div>
  )
}

function ExampleCard({ e }: { e: Example }) {
  return (
    <div className="rounded-xl border border-line bg-panel p-5">
      <CarSilhouette kind={kindForSegment(e.segment)} className="w-20 text-ink3" />
      <p className="mt-3 font-semibold leading-snug">{title(e)}</p>
      <p className="text-sm text-ink3">
        {e.spec} · {num(e.mileage)} km
      </p>
      <p className="font-display mt-3 text-3xl font-bold tabular-nums">{eur(e.price)}</p>
      <p className="text-sm text-ink2">
        usually {eurK(e.low)} – {eurK(e.high)}
      </p>
    </div>
  )
}

function PopularCard({ p }: { p: Popular }) {
  return (
    <Link
      href={valuationLink(p.make, p.model)}
      className="group rounded-xl border border-line bg-panel p-5 transition hover:border-ink3"
    >
      <CarSilhouette kind={kindForSegment(p.segment)} className="w-20 text-ink3 transition group-hover:text-accent" />
      <p className="mt-3 text-xs text-ink3">{p.make}</p>
      <p className="font-semibold">{p.model}</p>
      <p className="mt-2 text-sm text-ink2">
        {eurK(p.low)} – {eurK(p.high)}
      </p>
      <p className="mt-1 text-xs text-ink3">{num(p.listings)} listings</p>
    </Link>
  )
}

function KeptRow({ r, max }: { r: Kept; max: number }) {
  return (
    <li className="py-3">
      <div className="flex items-baseline justify-between gap-3">
        <span className="font-medium">
          {r.make} {r.model}
          {r.electric ? <span className="ml-1 text-xs text-ink3">(electric)</span> : null}
        </span>
        <span className="font-display text-xl font-bold tabular-nums">{r.kept_pct}%</span>
      </div>
      <div className="mt-2 h-1.5 rounded-full bg-panel2" aria-hidden="true">
        <div className="h-full rounded-full bg-accent" style={{ width: `${(r.kept_pct / max) * 100}%` }} />
      </div>
      <p className="mt-1 text-xs text-ink3">
        {eurK(r.new)} nearly new → {eurK(r.five)} at five years
      </p>
    </li>
  )
}

export default function HomePage() {
  const [featured, ...examples] = home.examples
  const maxKept = Math.max(...home.retention.best.map((r) => r.kept_pct))

  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      {/* hero: the one thing everyone comes for */}
      <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-14 md:grid-cols-[1.1fr_0.9fr] md:px-6 md:py-20">
        <div>
          <h1 className="font-display text-[clamp(42px,6vw,72px)] font-bold leading-[1.02] tracking-tight">
            What&apos;s your car worth?
          </h1>
          <p className="mt-5 max-w-[46ch] text-lg leading-8 text-ink2">
            Free estimates from {num(home.listings)} real listings across Europe. You get a price, the range most
            cars like yours are listed in, and what drives it.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link href="/valuation" className="btn-primary">
              Value my car
            </Link>
            <a href="#explore" className="text-[15px] font-medium text-ink2 underline-offset-4 hover:text-ink hover:underline">
              or browse popular models
            </a>
          </div>

          <p className="mt-10 text-sm text-ink3">Start with your brand</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {BRANDS.map((b) => (
              <Link
                key={b}
                href={valuationLink(b)}
                className="rounded-full border border-line bg-panel px-3.5 py-1.5 text-sm text-ink2 transition hover:border-ink3 hover:text-ink"
              >
                {b}
              </Link>
            ))}
          </div>
        </div>

        <FeaturedCard e={featured} />
      </section>

      {/* real examples: what an answer looks like */}
      <section className="border-t border-line bg-panel2/40">
        <div className="mx-auto max-w-6xl px-4 py-14 md:px-6">
          <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">A few cars we&apos;ve priced</h2>
          <p className="mt-2 text-ink2">Straight from the model, the same way your car will be.</p>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {examples.map((e) => (
              <ExampleCard key={`${e.make}-${e.model}-${e.year}`} e={e} />
            ))}
          </div>
        </div>
      </section>

      {/* explore: for the people who browse prices for fun */}
      <section id="explore" className="scroll-mt-20 border-t border-line">
        <div className="mx-auto max-w-6xl px-4 py-14 md:px-6">
          <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">Popular models</h2>
          <p className="mt-2 text-ink2">What they usually cost at about five years old. Tap one to value yours.</p>
          <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
            {home.popular.map((p) => (
              <PopularCard key={`${p.make}-${p.model}`} p={p} />
            ))}
          </div>
        </div>
      </section>

      <section className="border-t border-line bg-panel2/40">
        <div className="mx-auto max-w-6xl px-4 py-14 md:px-6">
          <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">Who keeps their value?</h2>
          <p className="mt-2 max-w-[60ch] text-ink2">
            How much of its price a car still asks at five years old, compared with a nearly new one. Out of{" "}
            {home.retention.models_compared} models with enough listings.
          </p>
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            <div className="rounded-xl border border-line bg-panel p-6">
              <h3 className="font-semibold">Holds its value best</h3>
              <ul className="mt-2 divide-y divide-line">
                {home.retention.best.map((r) => (
                  <KeptRow key={`${r.make}-${r.model}-${r.electric}`} r={r} max={maxKept} />
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-line bg-panel p-6">
              <h3 className="font-semibold">Drops fastest</h3>
              <ul className="mt-2 divide-y divide-line">
                {home.retention.worst.map((r) => (
                  <KeptRow key={`${r.make}-${r.model}-${r.electric}`} r={r} max={maxKept} />
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* honest small print, in plain words */}
      <section className="border-t border-line">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-14 md:grid-cols-3 md:px-6">
          <div>
            <h3 className="font-semibold">Where the numbers come from</h3>
            <p className="mt-2 text-sm leading-6 text-ink2">
              {num(home.listings)} used-car listings from AutoScout24 in seven European countries, from 2023 and
              2025, across {home.brands} brands and {num(home.models)} models.
            </p>
          </div>
          <div>
            <h3 className="font-semibold">What the price means</h3>
            <p className="mt-2 text-sm leading-6 text-ink2">
              It&apos;s what sellers ask for cars like yours in Western Europe. Final deals, private sales and other
              markets often land lower.
            </p>
          </div>
          <div>
            <h3 className="font-semibold">What the range means</h3>
            <p className="mt-2 text-sm leading-6 text-ink2">
              Eight in ten cars like yours are listed inside it. It gets wider when we&apos;ve seen fewer cars like
              yours.
            </p>
          </div>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-start justify-between gap-6 px-4 py-8 text-sm text-ink3 md:px-6">
          <div className="max-w-[60ch] space-y-1">
            <p>
              <span className="font-display text-base font-bold text-ink">
                Car<span className="text-accent">Val</span>
              </span>{" "}
              · a bachelor&apos;s thesis project
            </p>
            <p className="text-xs leading-5">
              Listings: AutoScout24 snapshots (Germany 2023 dataset, CC0, via Kaggle; Europe 2025). Car catalog
              derived from vehicle-makes-models (autoevolution data), ODbL 1.0.
            </p>
          </div>
          <div className="flex gap-5">
            <Link href="/valuation" className="transition hover:text-ink">
              Value a car
            </Link>
            <Link href="/#explore" className="transition hover:text-ink">
              Explore
            </Link>
            <Link href="/showroom" className="transition hover:text-ink">
              Showroom
            </Link>
          </div>
        </div>
      </footer>
    </main>
  )
}
