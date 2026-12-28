// Form dropdown data, one JSON per brand under /public/lookup
// (built by CARValML/scripts/build_eu_ui_lookup.py). Loaded on demand and cached.

export type EngineOption = {
  label: string // "4.2L V8 petrol · 450 HP" — the API parses liters and hp from it
  fuel: string | null // already in the model's vocabulary (Gasoline, Diesel, Electric/Gasoline …)
  hp: number
  liters: number | null
  years: number[] // every model year it was offered, with gaps kept (the A4's 2.0 petrol 150 HP: 2001-2007, 2019-)
  from: number // first and last of those years
  to: number
  gens?: string[] // real generations it was offered in ("8T", "F5"); an engine can carry over
  rare?: boolean // seldom sold in the EU (registrations): listed behind the form's "Other engine" option
}

export const SHAPE: Record<string, string> = {
  saloon: "Saloon", estate: "Estate", hatch: "Hatchback", sportback: "Sportback / Gran Coupé", coupe: "Coupé",
  cabrio: "Convertible", suv: "Regular SUV", van: "Van",
}

/** The shapes to choose from for this model and year; [] when there's nothing to choose. */
export function shapesFor(line: ModelLine | null, year: string): string[] {
  const y = Number(year)
  const shapes = Object.keys(SHAPE).filter((s) => line?.shapes?.[s]?.includes(y))
  return year && shapes.length > 1 ? shapes : []
}

/** The power of an engine the owner typed in because the list doesn't have it ("170 HP"), or "" for a listed one. */
export function typedPower(engine: string): string {
  return /^(\d+) HP$/.exec(engine)?.[1] ?? ""
}

/** Was this engine offered in that year? Uses the exact years, never the span from first to last. */
export function engineOfferedIn(engine: EngineOption, year: number): boolean {
  return engine.years ? engine.years.includes(year) : engine.from <= year && year <= engine.to
}

/** "2001–2007, 2019–2025": the engine's years as runs, for showing before a year is picked. */
export function engineYearsText(engine: EngineOption): string {
  const years = engine.years ?? [engine.from, engine.to]
  const runs: string[] = []
  let start = years[0]
  for (let i = 1; i <= years.length; i++) {
    if (i === years.length || years[i] !== years[i - 1] + 1) {
      runs.push(start === years[i - 1] ? `${start}` : `${start}–${years[i - 1]}`)
      start = years[i]
    }
  }
  return runs.join(", ")
}

export type Variant = {
  name: string // "RS 5", "M340i", "C 63 AMG", "911 Turbo S"
  tier: number // 0 standard · 1 sport · 2 performance · 3 halo
  level: string
  listings: number // listings of this version in the market data
  years: number[] // every year it was built (catalog)
  data_years: number[] // years the price model has actually seen
  transmissions: string[]
  drivetrains: string[]
  engines: EngineOption[]
}

export type Generation = {
  code: string // "B6", "E90", "Mk7"
  from: number
  to: number | null // null = still built
  facelift: number | null
}

export type ModelLine = {
  line: string
  segment: string
  listings: number
  has_data: boolean
  exterior_colors: string[]
  interior_colors: string[]
  shapes?: Record<string, number[]> // shape → registration years it was sold in; empty for one-shape models
  variants: Variant[]
  generations?: Generation[]
}

export type MakeIndexEntry = { name: string; slug: string; tier: number | null; has_data: boolean; lines: number }

let indexCache: Promise<MakeIndexEntry[]> | null = null
const makeCache = new Map<string, Promise<ModelLine[]>>()

export function loadMakes(): Promise<MakeIndexEntry[]> {
  indexCache ??= fetch("/lookup/index.json")
    .then((r) => r.json())
    .then((d: { makes: MakeIndexEntry[] }) => d.makes)
  return indexCache
}

// The price model prices at its newest market (2025, `market_year` in the API's answer), so the form only offers
// cars first registered up to then: newer models have no price data yet (user decision, 2026-11-11).
// Keep in step with the served model's market year when it's retrained on newer listings.
export const LAST_YEAR = 2025

function upToLastYear(lines: ModelLine[]): ModelLine[] {
  return lines
    .map((line) => ({
      ...line,
      variants: line.variants
        .map((v) => ({
          ...v,
          years: v.years.filter((y) => y <= LAST_YEAR),
          data_years: v.data_years.filter((y) => y <= LAST_YEAR),
          engines: v.engines
            .map((e) => {
              const years = (e.years ?? []).filter((y) => y <= LAST_YEAR)
              return { ...e, years, to: Math.min(e.to, LAST_YEAR) }
            })
            .filter((e) => e.years.length > 0 && e.from <= LAST_YEAR),
        }))
        .filter((v) => v.years.length > 0),
    }))
    .filter((line) => line.variants.length > 0)
}

export function loadLines(slug: string): Promise<ModelLine[]> {
  let p = makeCache.get(slug)
  if (!p) {
    p = fetch(`/lookup/${slug}.json`)
      .then((r) => r.json())
      .then((d: { lines: ModelLine[] }) => upToLastYear(d.lines))
    makeCache.set(slug, p)
  }
  return p
}

/** Generations built in a given year. Two or more = a changeover year, where the form asks which one. */
export function generationsForYear(line: ModelLine | null, year: string): Generation[] {
  if (!line?.generations || !year) return []
  const y = Number(year)
  return line.generations.filter((g) => g.from <= y && y <= (g.to ?? 9999))
}

/** The generations a version was actually built in: an RS 5 has no B10, even though the A5 does. */
export function generationsForVariant(line: ModelLine | null, variant: Variant | null): Generation[] {
  if (!line?.generations || !variant) return []
  const tagged = variant.engines.some((e) => e.gens?.length)
  return line.generations.filter(
    (g) =>
      variant.years.some((y) => g.from <= y && y <= (g.to ?? 9999)) &&
      (!tagged || variant.engines.some((e) => e.gens?.includes(g.code)))
  )
}

/** The years this exact car could have been registered in, oldest first: built as this version, in
 * this generation, with this engine. Lines without generation data are limited by version and engine only. */
export function yearsFor(variant: Variant | null, generation: Generation | null, engine = ""): number[] {
  if (!variant) return []
  const sameEngine = variant.engines.filter(
    (e) => e.label === engine && (!generation || !e.gens?.length || e.gens.includes(generation.code))
  )
  return variant.years
    .filter(
      (y) =>
        (!generation || (generation.from <= y && y <= (generation.to ?? 9999))) &&
        (!sameEngine.length || sameEngine.some((e) => engineOfferedIn(e, y)))
    )
    .sort((a, b) => a - b)
}

/** Engines available in a given model year (all of them when no year is picked yet), narrowed to
 * one generation when the user chose it in a changeover year. Engines without generation data stay. */
export function enginesForYear(variant: Variant | null, year: string, generation = ""): EngineOption[] {
  if (!variant) return []
  const y = Number(year)
  return variant.engines.filter(
    (e) =>
      (!year || engineOfferedIn(e, y)) &&
      (!generation || !e.gens?.length || e.gens.includes(generation))
  )
}
