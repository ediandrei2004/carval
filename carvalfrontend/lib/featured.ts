import fs from "node:fs"
import path from "node:path"
import featured from "../data/featured.json"

// The home page's featured cars (data/featured.json, built by CARValML/scripts/build_featured.py)
// and their photos. Server only: it looks into public/featured/ when the page is built, so a photo
// dropped there shows up after the next `npm run build`, with no code or data to edit.

export type FeaturedCar = (typeof featured.cars)[number]
export type Photo = { src: string; credit: string | null; creditUrl: string | null }

const DIR = path.join(process.cwd(), "public", "featured")
const TYPES = ["jpg", "jpeg", "webp", "avif", "png"]

type Credit = string | { credit: string; url?: string }

function credits(): Record<string, Credit> {
  try {
    return JSON.parse(fs.readFileSync(path.join(DIR, "credits.json"), "utf-8"))
  } catch {
    return {} // no file, or a typo in it: photos still show, just without a credit
  }
}

/** public/featured/<slug>.jpg (or .jpeg .webp .avif .png) if it exists, with its credit from credits.json. */
export function featuredPhoto(slug: string): Photo | null {
  for (const type of TYPES) {
    const file = path.join(DIR, `${slug}.${type}`)
    if (!fs.existsSync(file)) continue
    const c = credits()[slug]
    return {
      // the file's change time in the address, so a replaced photo isn't hidden by the browser's cache
      src: `/featured/${slug}.${type}?v=${Math.round(fs.statSync(file).mtimeMs / 1000)}`,
      credit: typeof c === "string" ? c : (c?.credit ?? null),
      creditUrl: typeof c === "object" && c?.url ? c.url : null,
    }
  }
  return null
}

/** The valuation form, opened with exactly this car filled in. */
export function valuationLink(car: FeaturedCar): string {
  const r = car.request
  const p = new URLSearchParams({
    make: r.manufacturer,
    model: r.model,
    variant: r.variant,
    tier: String(r.variant_tier),
    year: String(r.year),
    km: String(r.mileage),
    engine: r.engine,
    gearbox: r.transmission,
    drive: r.drivetrain,
    fuel: r.fuel_type,
  })
  if ("generation" in r && r.generation) p.set("gen", r.generation)
  return `/valuation?${p}`
}

export const featuredCars: FeaturedCar[] = featured.cars
export const featuredMarketYear: number = featured.market_year
