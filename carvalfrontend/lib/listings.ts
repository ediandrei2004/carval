// Listings: talks to the API's /listings routes (with the login cookie, see lib/account.ts).
import { api, API_URL } from "./account"

export type ListingStatus = "draft" | "published" | "sold"

/** The car, as the valuation form holds it (strings, since they come from form fields). */
export type CarFields = {
  manufacturer: string
  model: string
  variant: string
  variant_tier: string
  generation: string
  year: string
  mileage: string
  engine: string
  transmission: string
  drivetrain: string
  fuel_type: string
  exterior_color: string
  interior_color: string
  shape: string
}

/** The seller's words and price. */
export type SellerFields = {
  title_line: string
  asking_price: string
  city: string
  country: string
  body_type: string
  previous_owners: string
  description: string
  highlights: string
  equipment: string
  modifications: string
  service_history: string
  known_flaws: string
}

export type Photo = { id: number; url: string; position: number; width: number | null; height: number | null }

export type Valuation = {
  fair_price: number | null
  range_low: number | null
  range_high: number | null
  typical_low: number | null
  typical_high: number | null
  verdict: string | null
  difference_pct: number | null
  support_level: string | null
  valued_by: string | null
  market_year: number | null
  valued_at: string | null
}

export type Listing = {
  id: number
  status: ListingStatus
  seller_name: string
  is_owner: boolean
  created_at: string
  updated_at: string
  photos: Photo[]
  valuation: Valuation
  manufacturer: string
  model: string
  variant: string | null
  variant_tier: number | null
  generation: string | null
  year: number
  mileage: number
  engine: string | null
  fuel_type: string | null
  transmission: string | null
  drivetrain: string | null
  body_type: string | null
  exterior_color: string | null
  interior_color: string | null
  shape: string | null
  previous_owners: number | null
  title_line: string | null
  description: string | null
  highlights: string | null
  equipment: string | null
  modifications: string | null
  service_history: string | null
  known_flaws: string | null
  city: string | null
  country: string | null
  asking_price: number
}

export type ListingCard = Pick<Listing, "id" | "status" | "manufacturer" | "model" | "variant" | "year" | "mileage" |
  "engine" | "title_line" | "city" | "country" | "asking_price" | "created_at"> & {
  fair_price: number | null
  verdict: string | null
  difference_pct: number | null
  cover_url: string | null
}

export type ListingPage = { items: ListingCard[]; total: number; page: number; page_size: number }

export const EMPTY_CAR: CarFields = {
  manufacturer: "", model: "", variant: "", variant_tier: "", generation: "", year: "", mileage: "", engine: "",
  transmission: "", drivetrain: "", fuel_type: "", exterior_color: "", interior_color: "", shape: "",
}

export const EMPTY_SELLER: SellerFields = {
  title_line: "", asking_price: "", city: "", country: "RO", body_type: "", previous_owners: "", description: "",
  highlights: "", equipment: "", modifications: "", service_history: "", known_flaws: "",
}

/** An uploaded photo's address (the API serves them under /uploads). */
export function photoSrc(url: string): string {
  return `${API_URL}${url}`
}

/** "Audi A5 Sportback S5" → the version only when it adds something to the model name */
export function listingName(l: Pick<Listing, "manufacturer" | "model" | "variant">): string {
  const version = l.variant && l.variant.toLowerCase() !== l.model.toLowerCase() ? l.variant : ""
  return [l.manufacturer, version || l.model].join(" ")
}

const text = (s: string) => (s.trim() === "" ? null : s.trim())
const number = (s: string) => (s.trim() === "" ? null : Number(s))

/** The form's strings → the API's listing fields */
export function toPayload(car: CarFields, seller: SellerFields) {
  return {
    manufacturer: car.manufacturer,
    model: car.model,
    variant: text(car.variant),
    variant_tier: number(car.variant_tier),
    generation: text(car.generation),
    year: Number(car.year),
    mileage: Number(car.mileage),
    engine: text(car.engine),
    fuel_type: text(car.fuel_type),
    transmission: text(car.transmission),
    drivetrain: text(car.drivetrain),
    exterior_color: text(car.exterior_color),
    interior_color: text(car.interior_color),
    shape: text(car.shape),
    body_type: text(seller.body_type),
    previous_owners: number(seller.previous_owners),
    title_line: text(seller.title_line),
    description: text(seller.description),
    highlights: text(seller.highlights),
    equipment: text(seller.equipment),
    modifications: text(seller.modifications),
    service_history: text(seller.service_history),
    known_flaws: text(seller.known_flaws),
    city: text(seller.city),
    country: text(seller.country),
    asking_price: Number(seller.asking_price),
  }
}

/** A saved listing → the form's strings, for editing */
export function fromListing(l: Listing): { car: CarFields; seller: SellerFields } {
  const s = (v: string | number | null) => (v === null || v === undefined ? "" : String(v))
  return {
    car: {
      manufacturer: l.manufacturer, model: l.model, variant: s(l.variant), variant_tier: s(l.variant_tier),
      generation: s(l.generation), year: s(l.year), mileage: s(l.mileage), engine: s(l.engine),
      transmission: s(l.transmission), drivetrain: s(l.drivetrain), fuel_type: s(l.fuel_type),
      exterior_color: s(l.exterior_color), interior_color: s(l.interior_color), shape: s(l.shape),
    },
    seller: {
      title_line: s(l.title_line), asking_price: s(Math.round(l.asking_price)), city: s(l.city),
      country: s(l.country) || "RO", body_type: s(l.body_type), previous_owners: s(l.previous_owners),
      description: s(l.description), highlights: s(l.highlights), equipment: s(l.equipment),
      modifications: s(l.modifications), service_history: s(l.service_history), known_flaws: s(l.known_flaws),
    },
  }
}

const jsonBody = (method: string, data: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
})

export const listings = {
  browse: (params: { q?: string; sort?: string; page?: number } = {}) => {
    const qs = new URLSearchParams()
    if (params.q) qs.set("q", params.q)
    if (params.sort) qs.set("sort", params.sort)
    if (params.page) qs.set("page", String(params.page))
    return api<ListingPage>(`/listings${qs.size ? `?${qs}` : ""}`)
  },
  mine: () => api<Listing[]>("/listings/mine"),
  get: (id: number | string) => api<Listing>(`/listings/${id}`),
  create: (data: ReturnType<typeof toPayload> & { status: ListingStatus }) => api<Listing>("/listings", jsonBody("POST", data)),
  update: (id: number, data: Partial<ReturnType<typeof toPayload>> & { status?: ListingStatus }) =>
    api<Listing>(`/listings/${id}`, jsonBody("PATCH", data)),
  remove: (id: number) => api<void>(`/listings/${id}`, { method: "DELETE" }),
  // one photo per request: the site passes requests on to the API (next.config.ts) only up to 16 MB each, and
  // a phone's photos together easily pass that. Returns the new photos, in the order they were picked.
  addPhotos: async (id: number, files: File[]) => {
    const added: Photo[] = []
    for (const f of files) {
      const body = new FormData()
      body.append("photos", f)
      added.push(...(await api<Photo[]>(`/listings/${id}/photos`, { method: "POST", body })))
    }
    return added
  },
  reorderPhotos: (id: number, photoIds: number[]) => api<Photo[]>(`/listings/${id}/photos/order`, jsonBody("PUT", photoIds)),
  removePhoto: (id: number, photoId: number) => api<void>(`/listings/${id}/photos/${photoId}`, { method: "DELETE" }),
}

export const VERDICT_TEXT: Record<string, string> = {
  "suspiciously low": "Very low, check why",
  "good deal": "Good deal",
  fair: "Fair price",
  overpriced: "Above average",
  "far above market": "High",
}
