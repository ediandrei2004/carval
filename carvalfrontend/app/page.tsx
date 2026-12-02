import Link from "next/link"
import BrandLogo, { hasLogo } from "../components/BrandLogo"
import CarCard from "../components/CarCard"
import Topbar from "../components/Topbar"
import home from "../data/home.json"
import { featuredCars, featuredMarketYear, featuredPhoto, valuationLink } from "../lib/featured"
import { eur, num } from "../lib/format"

// The home page has one job: get anyone, a grandma included, to their car's value in one click.
// Everything below the button is for browsing. The numbers come from data/home.json and
// data/featured.json, built from the real listings and the live model (CARValML/scripts/).
// Layout and type come from the shared base in globals.css (see DESIGN.md).

const STEPS = [
  ["Pick your car", "Brand, model and version, or search for it above."],
  ["Add the year and the kilometres", "Engine and gearbox too, if you know them."],
  ["Get the price", "With the usual range and what moves it up or down."],
]

export default function HomePage() {
  const f = home.factors
  const pct = (x: number) => `${x > 0 ? "+" : "−"}${Math.abs(Math.round(x))}%`
  const facts: [string, string, string][] = [
    [pct(f.per_10k_km_pct), "for every 10,000 km", "The same car at the same age asks about this much less for every extra 10,000 km."],
    [pct(f.per_year_pct), "for every year", "And at the same mileage, every extra year takes about this much off the price."],
    [
      `${f.petrol_kept_pct}% vs ${f.diesel_kept_pct}%`,
      "petrol keeps more than diesel",
      `After five years, petrol cars still ask ${f.petrol_kept_pct}% of their nearly-new price, diesels ${f.diesel_kept_pct}%. Of ${f.fuel_lines_compared} models sold with both, the diesel kept more in only ${f.diesel_kept_more_share_pct}%.`,
    ],
    [
      pct(f.automatic_premium_pct),
      "for an automatic",
      `The same model and year with an automatic gearbox is listed about ${f.automatic_premium_pct}% higher than with a manual.`,
    ],
  ]

  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      {/* the one thing everyone comes for */}
      <section className="page grid gap-10 py-10 md:py-14 lg:grid-cols-[minmax(0,1fr)_400px] lg:items-end">
        <div>
          <h1 className="t-display">What&apos;s your car worth?</h1>
          <p className="mt-4 max-w-[46ch] text-lg leading-7 text-ink2">
            Free, in about a minute, from {num(home.listings_total)} real car listings across Europe.
          </p>
          <Link href="/valuation" className="btn-primary mt-7 !px-8 !py-3.5 !text-[17px]">
            Value my car
          </Link>
        </div>
        <ol className="border-t border-line">
          {STEPS.map(([title, text], i) => (
            <li key={title} className="flex gap-4 border-b border-line py-3">
              <span className="t-figure w-4 pt-[3px] text-[17px] text-ink3">{i + 1}</span>
              <div>
                <p className="font-semibold">{title}</p>
                <p className="t-meta">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* cars worth looking at, each with our price for it */}
      <section className="section">
        <div className="page">
          <h2 className="t-title">Featured cars</h2>
          <p className="t-body mt-1">
            What these go for on the {featuredMarketYear} market. Open one to change the year, kilometres or engine.
          </p>
          <div className="mt-7 grid gap-x-5 gap-y-9 sm:grid-cols-2 lg:grid-cols-4">
            {featuredCars.map((car) => (
              <CarCard
                key={car.slug}
                href={valuationLink(car)}
                title={`${car.request.year} ${car.title}`}
                facts={[...car.facts, `${num(car.request.mileage)} km`].join(", ")}
                meta={`Usually ${eur(car.typical_low)} – ${eur(car.typical_high)} · ${num(car.comparable)} similar listings`}
                chipLabel="Fair price"
                chipValue={eur(car.fair_price)}
                segment={car.segment}
                photo={featuredPhoto(car.slug)}
              />
            ))}
          </div>
        </div>
      </section>

      {/* brands */}
      <section className="section">
        <div className="page">
          <h2 className="t-title">Popular brands</h2>
          <p className="t-body mt-1">Pick one to value your car.</p>
          <div className="rule-grid mt-7 grid-cols-2 lg:grid-cols-5">
            {home.brands.map((b) => (
              <Link
                key={b.make}
                href={`/valuation?make=${encodeURIComponent(b.make)}`}
                className="rule-cell flex items-center gap-3 px-4 py-4"
              >
                {hasLogo(b.make) ? <BrandLogo make={b.make} className="hidden h-8 w-10 text-ink min-[420px]:block" /> : null}
                {/* min-w-0 + break-words: "Mercedes-Benz" must not push a two-column phone grid wider than the screen */}
                <div className="min-w-0">
                  <p className="font-semibold break-words">{b.make}</p>
                  {/* no price range here: a brand-wide middle-half range read like "the most a BMW costs" */}
                  <p className="t-meta">{num(b.listings)} cars</p>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* what moves a price, measured in our listings */}
      <section className="section">
        <div className="page">
          <h2 className="t-title">What makes a car hold its value?</h2>
          <p className="t-body mt-1">Measured on our listings, comparing otherwise identical cars.</p>
          <div className="rule-grid mt-7 sm:grid-cols-2 lg:grid-cols-4">
            {facts.map(([big, title, text]) => (
              <div key={title} className="px-5 py-5">
                <p className="t-figure text-[34px]">{big}</p>
                <h3 className="t-card mt-3">{title}</h3>
                <p className="t-body mt-1">{text}</p>
              </div>
            ))}
          </div>
          <p className="t-meta mt-5">
            Asking prices in Western Europe (2023 and 2025). Private sales and other markets, Romania included, often
            land lower.
          </p>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="page flex flex-wrap items-start justify-between gap-6 py-8">
          <div className="max-w-[60ch] space-y-1">
            <p className="t-meta">
              <span className="font-display text-base font-bold text-ink">
                Car<span className="text-accent">Val</span>
              </span>{" "}
              · a bachelor&apos;s thesis project
            </p>
            <p className="t-meta">
              Listings: AutoScout24 (Germany 2023 dataset, CC0, via Kaggle; Europe 2025). Car catalog derived from
              vehicle-makes-models (autoevolution data), ODbL 1.0.
            </p>
          </div>
          <div className="t-body flex gap-5">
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
