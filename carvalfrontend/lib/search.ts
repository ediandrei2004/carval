// The header search: brands, model lines and version names from /lookup/search.json
// (built by CARValML/scripts/build_search_index.py). One small file, loaded when the search is first used.

type SearchLine = { line: string; listings: number; variants: string[] }
type SearchMake = { name: string; has_data: boolean; lines: SearchLine[] }

export type SearchHit = {
  kind: "brand" | "model" | "version"
  label: string // "Audi", "Audi A5", "Audi RS6"
  meta: string // the grey text beside it
  href: string // the valuation form with this brand (and model) already picked
}

const MAX_HITS = 8

let indexCache: Promise<SearchMake[]> | null = null

export function loadSearchIndex(): Promise<SearchMake[]> {
  indexCache ??= fetch("/lookup/search.json")
    .then((r) => r.json())
    .then((d: { makes: SearchMake[] }) => d.makes)
  // a failed download must not stick: the next keystroke tries again
  indexCache.catch(() => (indexCache = null))
  return indexCache
}

/** "RS 6", "rs6" and "Citroën" must find each other: lower case, no accents, letters and digits only. */
function norm(s: string): string {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[^a-z0-9]+/g, "")
}

/** Does the query start the name, the name with its brand in front, or one of the name's words ("benz", "romeo")? */
function matches(q: string, name: string, make = ""): boolean {
  return (
    norm(name).startsWith(q) ||
    (make !== "" && q.length > norm(make).length && norm(make + name).startsWith(q)) ||
    // one letter would match a word in half the catalog ("a" finding every "… AMG")
    (q.length > 1 && name.split(/[\s/-]+/).some((word) => norm(word).startsWith(q)))
  )
}

function link(make: string, model?: string, variant?: string): string {
  const p = new URLSearchParams({ make })
  if (model) p.set("model", model)
  if (variant) p.set("variant", variant)
  return `/valuation?${p}`
}

/** Brands first, then models and versions: exact names on top, then the most listed. Typing a brand lists its models. */
export function searchCars(makes: SearchMake[], query: string): SearchHit[] {
  const q = norm(query)
  if (!q) return []

  const brands: SearchHit[] = []
  const cars: (SearchHit & { listings: number; exact: boolean })[] = []
  // "m3" must put the BMW M3 above the M340i and the Infiniti M30
  const exact = (name: string, make: string) => norm(name) === q || norm(make + name) === q

  for (const m of makes) {
    const brandHit = matches(q, m.name)
    if (brandHit) {
      brands.push({
        kind: "brand",
        label: m.name,
        meta: m.has_data ? `${m.lines.length} models` : "no market data yet",
        href: link(m.name),
      })
    }
    for (const l of m.lines) {
      if (brandHit || matches(q, l.line, m.name)) {
        cars.push({
          kind: "model",
          label: `${m.name} ${l.line}`,
          meta: l.listings ? `${l.listings.toLocaleString("en-US")} ${l.listings === 1 ? "listing" : "listings"}` : "no listings yet",
          href: link(m.name, l.line),
          listings: l.listings + 0.5, // a model line before its own versions
          exact: exact(l.line, m.name),
        })
      }
      if (brandHit) continue // "audi" should list Audi's models, not every version of each
      for (const v of l.variants) {
        if (matches(q, v, m.name)) {
          cars.push({
            kind: "version",
            label: `${m.name} ${v}`,
            meta: `${l.line} version`,
            href: link(m.name, l.line, v),
            listings: l.listings,
            exact: exact(v, m.name),
          })
        }
      }
    }
  }

  cars.sort((a, b) => Number(b.exact) - Number(a.exact) || b.listings - a.listings)
  return [...brands.slice(0, 2), ...cars].slice(0, MAX_HITS).map(({ kind, label, meta, href }) => ({ kind, label, meta, href }))
}
