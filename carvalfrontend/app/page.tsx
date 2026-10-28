import Link from "next/link"
import BrandLogo, { hasLogo } from "../components/BrandLogo"
import FeaturedCar from "../components/FeaturedCar"
import ListingStrip, { StripListing } from "../components/ListingStrip"
import Topbar from "../components/Topbar"
import VehicleTypes from "../components/VehicleTypes"
import home from "../data/home.json"
import { eurK, num } from "../lib/format"

// The home page has one job: get anyone, a grandma included, to their car's value in one click.
// Everything below the button is for browsing. All numbers come from data/home.json, built from
// the real listings and the live model by CARValML/scripts/build_home_data.py.

type Brand = (typeof home.brands)[number]

function BrandTile({ b }: { b: Brand }) {
  return (
    <Link
      href={`/valuation?make=${encodeURIComponent(b.make)}`}
      className="group min-w-0 rounded-xl border border-line bg-panel p-4 text-center transition hover:border-accent sm:p-5"
    >
      {/* the logo (or, without one, the name in large type) in a fixed-height slot so tiles line up */}
      <div className="grid h-14 place-items-center">
        <BrandLogo
          make={b.make}
          className="h-12 w-20 text-ink transition group-hover:text-accent"
          fallbackClassName="font-display text-xl font-bold leading-tight break-words transition group-hover:text-accent"
        />
      </div>
      {/* min-w-0 + break-words: "Mercedes-Benz" must not push a two-column phone grid wider than the screen */}
      {hasLogo(b.make) ? <p className="mt-3 font-semibold break-words">{b.make}</p> : <div className="mt-3" />}
      <p className="mt-0.5 text-sm text-ink2">{num(b.listings)} cars</p>
      <p className="text-xs text-ink3">
        mostly {eurK(b.low)} – {eurK(b.high)}
      </p>
    </Link>
  )
}

function Fact({ big, title, children }: { big: string; title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-panel p-6">
      <p className="font-display text-4xl font-bold text-accent tabular-nums">{big}</p>
      <h3 className="mt-2 font-semibold">{title}</h3>
      <p className="mt-2 text-sm leading-6 text-ink2">{children}</p>
    </div>
  )
}

export default function HomePage() {
  const f = home.factors
  const pct = (x: number) => `${x > 0 ? "+" : "−"}${Math.abs(Math.round(x))}%`

  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      {/* the featured car is the hero image, Cars & Bids style */}
      <section className="mx-auto max-w-[1360px] px-4 pt-6 md:px-8">
        <FeaturedCar car={{ ...(home.featured as StripListing), photos: home.featured.photos }} />
      </section>

      {/* the one thing everyone comes for */}
      <section className="mx-auto max-w-3xl px-4 pb-14 pt-12 text-center md:pt-16">
        <h1 className="font-display text-[clamp(44px,7vw,80px)] font-bold leading-[1.02] tracking-tight">
          What&apos;s your car worth?
        </h1>
        <p className="mx-auto mt-5 max-w-[40ch] text-lg leading-8 text-ink2">
          Free, in about a minute, from {num(home.listings_total)} real car listings across Europe.
        </p>
        <Link href="/valuation" className="btn-primary mt-9 !px-9 !py-4 !text-lg">
          Value my car
        </Link>
      </section>

      {/* browse: real listings sliding past, each with our verdict */}
      <section className="border-t border-line py-14">
        <div className="mx-auto flex max-w-[1360px] flex-wrap items-end justify-between gap-4 px-4 md:px-8">
          <div>
            <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">Browse listings</h2>
            <p className="mt-1 text-ink2">Real cars for sale, and what we think of the price.</p>
          </div>
          <Link href="/showroom" className="text-[15px] font-medium text-accent underline-offset-4 hover:underline">
            See all listings
          </Link>
        </div>
        <div className="mx-auto mt-6 max-w-[1360px] px-4 md:px-8">
          {/* while the listing window is being designed: one A5 on repeat (see build_home_data.DEMO) */}
          <ListingStrip
            listings={home.listings as StripListing[]}
            repeat={home.listings.length < 6 ? Math.ceil(8 / home.listings.length) : 1}
          />
        </div>
      </section>

      {/* vehicle types: our drawn side views, how mobile.de and AutoScout24 let you browse */}
      <section className="border-t border-line">
        <div className="mx-auto max-w-[1360px] px-4 py-14 md:px-8">
          <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">Vehicle types</h2>
          <p className="mt-1 text-ink2">From city hatchbacks to supercars.</p>
          <div className="mt-8">
            <VehicleTypes types={home.types} />
          </div>
        </div>
      </section>

      {/* brands */}
      <section className="border-t border-line">
        <div className="mx-auto max-w-[1360px] px-4 py-14 md:px-8">
          <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">Popular brands</h2>
          <p className="mt-1 text-ink2">Pick one to value your car.</p>
          <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
            {home.brands.map((b) => (
              <BrandTile key={b.make} b={b} />
            ))}
          </div>
        </div>
      </section>

      {/* what moves a price, measured in our listings */}
      <section className="border-t border-line">
        <div className="mx-auto max-w-[1360px] px-4 py-14 md:px-8">
          <h2 className="font-display text-3xl font-bold tracking-tight md:text-4xl">What makes a car hold its value?</h2>
          <p className="mt-1 max-w-[60ch] text-ink2">Measured on our listings, comparing otherwise identical cars.</p>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Fact big={pct(f.per_10k_km_pct)} title="for every 10,000 km">
              The same car at the same age asks about this much less for every extra 10,000 km.
            </Fact>
            <Fact big={pct(f.per_year_pct)} title="for every year">
              And at the same mileage, every extra year takes about this much off the price.
            </Fact>
            <Fact big={`${f.petrol_kept_pct}% vs ${f.diesel_kept_pct}%`} title="petrol keeps more than diesel">
              After five years, petrol cars still ask {f.petrol_kept_pct}% of their nearly-new price, diesels{" "}
              {f.diesel_kept_pct}%. Of {f.fuel_lines_compared} models sold with both, the diesel kept more in only{" "}
              {f.diesel_kept_more_share_pct}%.
            </Fact>
            <Fact big={pct(f.automatic_premium_pct)} title="for an automatic">
              The same model and year with an automatic gearbox is listed about {f.automatic_premium_pct}% higher than
              with a manual.
            </Fact>
          </div>
          <p className="mt-6 text-xs text-ink3">
            Asking prices in Western Europe (2023 and 2025). Private sales and other markets, Romania included, often
            land lower.
          </p>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-[1360px] flex-wrap items-start justify-between gap-6 px-4 py-8 text-sm text-ink3 md:px-6">
          <div className="max-w-[60ch] space-y-1">
            <p>
              <span className="font-display text-base font-bold text-ink">
                Car<span className="text-accent">Val</span>
              </span>{" "}
              · a bachelor&apos;s thesis project
            </p>
            <p className="text-xs leading-5">
              Listings: AutoScout24 (Germany 2023 dataset, CC0, via Kaggle; Europe 2025). Car catalog derived from
              vehicle-makes-models (autoevolution data), ODbL 1.0.
            </p>
          </div>
          <div className="flex gap-5">
            <Link href="/valuation" className="transition hover:text-ink">
              Value a car
            </Link>
            <Link href="/showroom" className="transition hover:text-ink">
              Listings
            </Link>
          </div>
        </div>
      </footer>
    </main>
  )
}
