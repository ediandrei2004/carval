"use client"

import Link from "next/link"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import { ApiError } from "../lib/account"
import { eur, num } from "../lib/format"
import { Listing, listingName, listings, ListingStatus, photoSrc, VERDICT_TEXT } from "../lib/listings"
import PhotoSlot from "./PhotoSlot"
import PriceBands, { verdictTone } from "./PriceBands"

const FUEL: Record<string, string> = {
  Gasoline: "Petrol", Diesel: "Diesel", "Electric/Gasoline": "Petrol hybrid", "Electric/Diesel": "Diesel hybrid",
  Electric: "Electric", LPG: "LPG", CNG: "Natural gas", Ethanol: "Ethanol",
}
const DRIVE: Record<string, string> = { "4WD": "All-wheel drive", "Front Wheel Drive": "Front-wheel drive", "Rear Wheel Drive": "Rear-wheel drive" }
const COUNTRY: Record<string, string> = {
  RO: "Romania", AT: "Austria", BE: "Belgium", BG: "Bulgaria", CZ: "Czechia", DE: "Germany", ES: "Spain", FR: "France",
  HU: "Hungary", IT: "Italy", LU: "Luxembourg", MD: "Moldova", NL: "Netherlands", PL: "Poland", SK: "Slovakia",
}

// A listing from the database: the photos, the car, the seller's words, and our model's view of the asking price.
export default function ListingView({ id }: { id: string }) {
  const [listing, setListing] = useState<Listing | null>(null)
  const [problem, setProblem] = useState<"missing" | "offline" | null>(null)

  useEffect(() => {
    let alive = true
    listings
      .get(id)
      .then((l) => alive && setListing(l))
      .catch((err) => alive && setProblem(err instanceof ApiError && err.status === 404 ? "missing" : "offline"))
    return () => {
      alive = false
    }
  }, [id])

  if (problem) {
    return (
      <div className="page py-16">
        <h1 className="t-display">{problem === "missing" ? "Listing not found" : "We couldn't load this listing"}</h1>
        <p className="t-body mt-2">
          {problem === "missing" ? "It may have been removed, or it isn't published yet." : "Please try again in a moment."}
        </p>
        <Link href="/cars" className="link mt-6 inline-block">Browse listings</Link>
      </div>
    )
  }
  if (!listing) return <div className="page py-16"><p className="t-body">Loading the listing…</p></div>
  return <Loaded listing={listing} onChange={setListing} />
}

function Loaded({ listing: l, onChange }: { listing: Listing; onChange: (l: Listing) => void }) {
  const title = `${l.year} ${listingName(l)}`
  const place = [l.city, l.country ? COUNTRY[l.country] ?? l.country : null].filter(Boolean).join(", ")
  const facts: [string, string | null][] = [
    ["Brand", l.manufacturer],
    ["Model", l.model],
    ["Version", l.variant && l.variant !== l.model ? l.variant : null],
    ["Generation", l.generation],
    ["First registered", String(l.year)],
    ["Mileage", `${num(l.mileage)} km`],
    ["Engine", l.engine],
    ["Fuel", l.fuel_type ? FUEL[l.fuel_type] ?? l.fuel_type : null],
    ["Gearbox", l.transmission],
    ["Drivetrain", l.drivetrain ? DRIVE[l.drivetrain] ?? l.drivetrain : null],
    ["Body", l.body_type],
    ["Exterior colour", l.exterior_color],
    ["Interior colour", l.interior_color],
    ["Previous owners", l.previous_owners !== null ? String(l.previous_owners) : null],
    ["Location", place || null],
  ]
  const sections: [string, string | null][] = [
    ["Description", l.description], ["Highlights", l.highlights], ["Equipment", l.equipment],
    ["Modifications", l.modifications], ["Service history", l.service_history], ["Known flaws", l.known_flaws],
  ]

  return (
    <div className="page pb-20 pt-6">
      {l.is_owner ? <OwnerBar listing={l} onChange={onChange} /> : null}

      {/* the title first, then two columns: photos and the car on the left, the price beside them, so the asking
          price and our verdict are in view without scrolling past a full-width photo */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="t-display">{title}</h1>
        {l.status === "sold" ? <span className="rounded-[var(--radius)] border border-line px-2 py-1 text-sm font-semibold">Sold</span> : null}
      </div>
      {l.title_line ? <p className="t-body mt-2 text-[17px]">{l.title_line}</p> : null}
      <p className="t-meta mt-2">
        {[place, `Sold by ${l.seller_name}`, `Listed ${new Date(l.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}`]
          .filter(Boolean).join(" · ")}
      </p>

      <div className="mt-6 grid gap-10 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <Gallery listing={l} title={title} />

          <section className="mt-10">
            <h2 className="t-title">The car</h2>
            <dl className="rule-grid mt-4 grid-cols-1 sm:grid-cols-2">
              {facts.filter(([, v]) => v).map(([k, v]) => (
                <div key={k} className="rule-cell flex justify-between gap-4 px-4 py-3">
                  <dt className="text-ink3">{k}</dt>
                  <dd className="text-right font-medium">{v}</dd>
                </div>
              ))}
            </dl>
          </section>

          {sections.filter(([, v]) => v).map(([heading, body]) => (
            <section key={heading} className="mt-10">
              <h2 className="t-title">{heading}</h2>
              <Prose text={body as string} />
            </section>
          ))}
        </div>

        <aside className="lg:sticky lg:top-24 lg:self-start">
          <PricePanel listing={l} />
        </aside>
      </div>
    </div>
  )
}

// One line per bullet when the seller wrote a list, paragraphs otherwise.
function Prose({ text }: { text: string }) {
  const lines = text.split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
  const listy = lines.length > 1 && lines.every((s) => s.length < 140)
  if (listy) {
    return (
      <ul className="t-body mt-3 list-disc space-y-1 pl-5">
        {lines.map((s, i) => <li key={i}>{s.replace(/^[-•*]\s*/, "")}</li>)}
      </ul>
    )
  }
  return <div className="t-body mt-3 space-y-3">{text.split(/\n\s*\n/).map((p, i) => <p key={i} className="whitespace-pre-line">{p.trim()}</p>)}</div>
}

function Gallery({ listing: l, title }: { listing: Listing; title: string }) {
  const [shown, setShown] = useState(0)
  const photos = l.photos
  const current = photos[Math.min(shown, photos.length - 1)]
  return (
    <div>
      <PhotoSlot src={current ? photoSrc(current.url) : null} alt={title} />
      {photos.length > 1 ? (
        <div className="mt-2 grid grid-cols-5 gap-2 sm:grid-cols-8">
          {photos.map((p, i) => (
            <button key={p.id} type="button" onClick={() => setShown(i)} aria-label={`Photo ${i + 1}`}
              className={`overflow-hidden rounded-[var(--radius)] border-2 ${i === shown ? "border-accent" : "border-transparent opacity-80 hover:opacity-100"}`}>
              {/* eslint-disable-next-line @next/next/no-img-element -- photos served by our API, already resized on upload */}
              <img src={photoSrc(p.url)} alt="" className="aspect-[3/2] w-full object-cover" loading="lazy" />
            </button>
          ))}
        </div>
      ) : null}
    </div>
  )
}

function PricePanel({ listing: l }: { listing: Listing }) {
  const v = l.valuation
  const valueLink = `/valuation?${new URLSearchParams(Object.entries({
    make: l.manufacturer, model: l.model, variant: l.variant ?? "", tier: l.variant_tier?.toString() ?? "",
    gen: l.generation ?? "", year: String(l.year), km: String(l.mileage), engine: l.engine ?? "",
    gearbox: l.transmission ?? "", drive: l.drivetrain ?? "", fuel: l.fuel_type ?? "",
  }).filter(([, val]) => val))}`
  return (
    <div className="border-t border-line pt-5 lg:border-t-0 lg:pt-0">
      <p className="t-meta">Asking price</p>
      <p className="t-figure text-[44px] leading-none">{eur(l.asking_price)}</p>

      {v.fair_price ? (
        <div className="mt-2">
          {v.verdict ? (
            <p className={`text-[17px] font-semibold ${verdictTone(v.verdict)}`}>{VERDICT_TEXT[v.verdict] ?? v.verdict}</p>
          ) : null}
          {v.range_low ? (
            <p className="t-body mt-1">
              Cars like this: entry <b className="text-ink">{eur(v.range_low)}</b> · typical <b className="text-ink">{eur(v.fair_price)}</b>
            </p>
          ) : null}
          {v.range_low && v.range_high && v.typical_low && v.typical_high ? (
            <PriceBands
              edges={{ low: v.range_low, typicalLow: v.typical_low, typicalHigh: v.typical_high, high: v.range_high }}
              marker={{ value: l.asking_price, label: "This car" }}
            />
          ) : null}
          {v.typical_low && v.typical_high ? (
            <p className="t-body mt-3">Half of similar cars ask between {eur(v.typical_low)} and {eur(v.typical_high)}.</p>
          ) : null}
          <p className="t-meta mt-3">
            Priced by our model ({v.valued_by}) from European listings{v.market_year ? `, ${v.market_year} market prices` : ""}, when
            the listing was saved. Asking prices, not sale prices.
          </p>
        </div>
      ) : (
        <p className="t-meta mt-6">Our model couldn&apos;t price this car.</p>
      )}

      <Link href={valueLink} className="btn-ghost mt-6 inline-block">Value a car like this</Link>
    </div>
  )
}

function OwnerBar({ listing: l, onChange }: { listing: Listing; onChange: (l: Listing) => void }) {
  const router = useRouter()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  const STATUS: Record<ListingStatus, string> = { draft: "Draft: only you can see it", published: "Published", sold: "Sold" }

  async function setStatus(status: ListingStatus) {
    setBusy(true)
    setError("")
    try {
      onChange(await listings.update(l.id, { status }))
    } catch (err) {
      setError(err instanceof Error ? err.message : "That didn't work.")
    }
    setBusy(false)
  }

  async function remove() {
    if (!window.confirm("Delete this listing and its photos for good?")) return
    setBusy(true)
    try {
      await listings.remove(l.id)
      router.push("/my-listings")
    } catch (err) {
      setError(err instanceof Error ? err.message : "That didn't work.")
      setBusy(false)
    }
  }

  return (
    <div className="mb-5 flex flex-wrap items-center gap-3 border-b border-line pb-4">
      <span className="text-sm font-semibold">{STATUS[l.status]}</span>
      <span className="flex-1" />
      <Link href={`/cars/${l.id}/edit`} className="btn-ghost !px-4 !py-2 text-sm">Edit</Link>
      {l.status === "draft" ? <button type="button" className="btn-primary !px-4 !py-2 text-sm" disabled={busy} onClick={() => setStatus("published")}>Publish</button> : null}
      {l.status === "published" ? <button type="button" className="btn-ghost !px-4 !py-2 text-sm" disabled={busy} onClick={() => setStatus("sold")}>Mark as sold</button> : null}
      {l.status !== "draft" ? <button type="button" className="btn-ghost !px-4 !py-2 text-sm" disabled={busy} onClick={() => setStatus("draft")}>Unpublish</button> : null}
      <button type="button" className="px-2 py-2 text-sm text-[var(--bad)] hover:underline" disabled={busy} onClick={remove}>Delete</button>
      {error ? <p role="alert" className="w-full text-sm text-[var(--bad)]">{error}</p> : null}
    </div>
  )
}
