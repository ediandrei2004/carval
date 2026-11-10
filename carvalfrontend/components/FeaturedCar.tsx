import Link from "next/link"
import { eur, num } from "../lib/format"
import CarSilhouette, { kindForSegment } from "./CarSilhouette"
import type { StripListing } from "./ListingStrip"

// The featured car, Cars & Bids style: one big photo and four smaller ones, the car's name on the
// photo, and our verdict where an auction site would show the bid. Tiles without a photo yet show
// the body-type drawing until real listings with full galleries exist.

type Featured = StripListing & { photos: string[] }

const FUEL: Record<string, string> = {
  Gasoline: "petrol", Diesel: "diesel", Electric: "electric", "Electric/Gasoline": "petrol hybrid",
  "Electric/Diesel": "diesel hybrid", LPG: "LPG", CNG: "natural gas", Ethanol: "ethanol",
}
const VERDICT: Record<string, string> = { "good deal": "Good deal", fair: "Fair price", overpriced: "Above market" }

function Tile({ src, alt, segment, className }: { src?: string; alt: string; segment: string; className: string }) {
  if (src) {
    // eslint-disable-next-line @next/next/no-img-element -- static demo photos; no optimizer needed
    return <img src={src} alt={alt} className={`${className} h-full w-full object-cover`} draggable={false} />
  }
  return (
    <div className={`${className} grid h-full w-full place-items-center bg-panel2`}>
      <div className="text-center">
        <CarSilhouette kind={kindForSegment(segment)} className="mx-auto w-20 text-ink3" />
        <p className="mt-2 text-[11px] text-ink3">More photos soon</p>
      </div>
    </div>
  )
}

export default function FeaturedCar({ car }: { car: Featured }) {
  const name = car.title ?? `${car.make} ${car.model}`
  const spec = `${car.gearbox}, ${car.liters.toFixed(1)}L ${FUEL[car.fuel] ?? car.fuel}, ${car.hp} hp`
  const thumbs = [1, 2, 3, 4].map((i) => car.photos[i])

  // wide and short like Cars & Bids: about 4:1 overall, the big photo ~63% of the width
  return (
    <div className="grid gap-1.5 overflow-hidden rounded-2xl md:aspect-[4/1] md:grid-cols-[3.4fr_1fr_1fr] md:grid-rows-2">
      {/* the big photo, with the car's story on it */}
      <div className="relative aspect-[16/9] md:row-span-2 md:aspect-auto">
        <Tile src={car.photos[0]} alt={`${car.year} ${name}`} segment={car.segment} className="" />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-black/55 via-transparent to-black/65" />
        {/* the whole photo opens the listing page */}
        <Link href={`/listings/${car.id}`} className="absolute inset-0 z-10" aria-label={`See the full listing: ${car.year} ${name}`} />
        <span className="absolute left-4 top-4 rounded-md bg-black/60 px-2.5 py-1 text-xs font-semibold uppercase tracking-wide text-white">
          Featured
        </span>
        <div className="absolute right-4 top-4 max-w-[70%] text-right text-white">
          <p className="text-lg font-semibold leading-snug drop-shadow md:text-2xl">
            {car.year} {name}
          </p>
          <p className="text-sm text-white/85 drop-shadow">{spec}</p>
        </div>
        <div className="absolute bottom-4 left-4 right-4 flex flex-wrap items-center justify-between gap-3 text-white">
          <div className="flex flex-wrap items-center gap-2 rounded-lg bg-black/60 px-3 py-1.5 text-sm">
            <span className="font-semibold">{VERDICT[car.verdict] ?? car.verdict}</span>
            <span className="text-white/70">·</span>
            <span>
              Asking <b>{eur(car.price)}</b>
            </span>
            <span className="text-white/70">·</span>
            <span>
              Our price <b>{eur(car.fair_price)}</b>
            </span>
          </div>
          <span className="rounded-lg bg-black/60 px-3 py-1.5 text-sm">{num(car.mileage)} km</span>
        </div>
      </div>

      {/* four smaller photos: on phones a row under the big one */}
      <div className="grid grid-cols-4 gap-1.5 md:contents">
        {thumbs.map((src, i) => (
          <div key={i} className="aspect-[4/3] md:aspect-auto">
            <Tile src={src} alt={`${name}, photo ${i + 2}`} segment={car.segment} className="" />
          </div>
        ))}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 bg-panel px-4 py-3 md:col-span-3 md:hidden">
        <span className="text-sm text-ink2">{car.generation}</span>
        <Link href={`/valuation?make=${encodeURIComponent(car.make)}&model=${encodeURIComponent(car.model)}`} className="text-sm font-medium text-accent">
          Value a car like this
        </Link>
      </div>
    </div>
  )
}
