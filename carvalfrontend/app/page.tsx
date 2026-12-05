import Link from "next/link"
import BrandLogo, { hasLogo } from "../components/BrandLogo"
import CarCard from "../components/CarCard"
import HeroCars, { HeroSlide } from "../components/HeroCars"
import Topbar from "../components/Topbar"
import home from "../data/home.json"
import { featuredCars, featuredMarketYear, featuredPhoto, valuationLink } from "../lib/featured"
import { eur, num } from "../lib/format"
import { Listing, ListingPage, listingName, VERDICT_TEXT } from "../lib/listings"

// The home page has one job: get anyone, a grandma included, to their car's value in one click.
// Everything below the button is for browsing. The numbers come from data/home.json and
// data/featured.json, built from the real listings and the live model (CARValML/scripts/).
// Layout and type come from the shared base in globals.css (see DESIGN.md).

const STEPS = [
  ["Pick your car", "Brand, model and version, or search for it above."],
  ["Add the year and the kilometres", "Engine and gearbox too, if you know them."],
  ["Get the price", "With the usual range and what moves it up or down."],
]

// the big photo asks the API for the newest listings once a minute, so a new listing shows up without a rebuild
export const revalidate = 60

const API_URL = process.env.NEXT_PUBLIC_API_URL

// The hero car: the newest published listing with photos, shown photo by photo (outside, inside, details),
// like the top of a Cars & Bids listing. Without one, or if the API is down, the featured cars take its place.
async function heroCarSlides(): Promise<HeroSlide[]> {
  try {
    const res = await fetch(`${API_URL}/listings`, { next: { revalidate: 60 } })
    if (!res.ok) return []
    const page: ListingPage = await res.json()
    const first = page.items.find((l) => l.cover_url)
    if (!first) return []
    const full = await fetch(`${API_URL}/listings/${first.id}`, { next: { revalidate: 60 } })
    if (!full.ok) return []
    const l: Listing = await full.json()
    const title = `${l.year} ${listingName(l)}`
    return [...l.photos]
      .sort((x, y) => x.position - y.position)
      .slice(0, 12)
      .map((p, i) => ({
        key: `photo-${p.id}`,
        href: `/cars/${l.id}`,
        title,
        alt: `${title}, photo ${i + 1}`,
        facts: [l.title_line || l.engine, `${num(l.mileage)} km`, l.city].filter(Boolean).join(", "),
        chipLabel: "Asking",
        chipValue: eur(l.asking_price),
        note: l.valuation.verdict
          ? `${VERDICT_TEXT[l.valuation.verdict] ?? l.valuation.verdict}, says our model · for sale on CarVal`
          : "For sale on CarVal",
        // relative, so it works on a phone too: next.config.ts passes /uploads on to the API
        photo: { src: p.url, credit: null, creditUrl: null },
      }))
  } catch {
    return []
  }
}

function featuredSlides(): HeroSlide[] {
  return featuredCars.flatMap((car) => {
    const photo = featuredPhoto(car.slug)
    if (!photo) return []
    return [{
      key: `featured-${car.slug}`,
      href: valuationLink(car),
      title: `${car.request.year} ${car.title}`,
      facts: [...car.facts, `${num(car.request.mileage)} km`].join(", "),
      chipLabel: "Fair price",
      chipValue: eur(car.fair_price),
      note: `Usually ${eur(car.typical_low)} – ${eur(car.typical_high)}`,
      photo,
    }]
  })
}

export default async function HomePage() {
  const carSlides = await heroCarSlides()
  const slides = carSlides.length ? carSlides : featuredSlides()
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

      {/* the one thing everyone comes for, beside a big photo of a real car */}
      <section className="page grid gap-8 py-8 md:py-12 lg:grid-cols-[minmax(0,5fr)_minmax(0,8fr)] lg:items-center lg:gap-12">
        <div>
          <h1 className="t-display">What&apos;s your car worth?</h1>
          <p className="mt-4 max-w-[46ch] text-lg leading-7 text-ink2">
            Free, in about a minute, from {num(home.listings_total)} real car listings across Europe.
          </p>
          <Link href="/valuation" className="btn-primary mt-7 !px-8 !py-3.5 !text-[17px]">
            Value my car
          </Link>
          <ol className="mt-9 border-t border-line">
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
        </div>
        <HeroCars slides={slides} unit={carSlides.length ? "photo" : "car"} />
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
            Asking prices in Western Europe, at 2025 levels (the 2023 listings are adjusted by how much prices moved since). Private sales and other markets, Romania included, often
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
