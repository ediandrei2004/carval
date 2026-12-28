"use client"

import PriceBands, { verdictTone } from "./PriceBands"
import { useRouter } from "next/navigation"
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { predictCar, PredictionResponse } from "../lib/api"
import { applyCarChange } from "../lib/carChange"
import { eur, num } from "../lib/format"
import {
  CarFields, EMPTY_CAR, EMPTY_SELLER, fromListing, Listing, listingName, listings, ListingStatus, SellerFields,
  toPayload, VERDICT_TEXT,
} from "../lib/listings"
import CarForm from "./CarForm"

const COUNTRIES: [string, string][] = [
  ["RO", "Romania"], ["AT", "Austria"], ["BE", "Belgium"], ["BG", "Bulgaria"], ["CZ", "Czechia"], ["DE", "Germany"],
  ["ES", "Spain"], ["FR", "France"], ["HU", "Hungary"], ["IT", "Italy"], ["LU", "Luxembourg"], ["MD", "Moldova"],
  ["NL", "Netherlands"], ["PL", "Poland"], ["SK", "Slovakia"],
]
const BODIES = ["Sedan", "Estate", "Hatchback", "Sportback / liftback", "Coupe", "Convertible", "SUV", "MPV", "Pickup", "Van"]
const MAX_PHOTOS = 30

type Props = { existing?: Listing } // editing an existing listing, else a new one

// Selling a car in two steps: the car (the valuation form's questions, so the model can price it), then the listing
// (the seller's words, price and photos) with the model's view of the asking price beside it.
export default function ListingForm({ existing }: Props) {
  const router = useRouter()
  const editing = Boolean(existing)
  const start = existing ? fromListing(existing) : { car: EMPTY_CAR, seller: EMPTY_SELLER }
  const [step, setStep] = useState<1 | 2>(editing ? 2 : 1)
  const [car, setCar] = useState<CarFields>(start.car)
  const [seller, setSeller] = useState<SellerFields>(start.seller)
  const [files, setFiles] = useState<File[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")

  const onCarChange = useCallback((name: string, value: string) => setCar((prev) => applyCarChange(prev, name, value)), [])
  const set = (name: keyof SellerFields) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setSeller((prev) => ({ ...prev, [name]: e.target.value }))

  async function save(status: ListingStatus | undefined) {
    setError("")
    if (!(Number(seller.asking_price) > 0)) {
      setError("Please enter an asking price.")
      return
    }
    setBusy(true)
    try {
      const payload = toPayload(car, seller)
      if (existing) {
        await listings.update(existing.id, status ? { ...payload, status } : payload)
        router.push(`/cars/${existing.id}`)
        return
      }
      const created = await listings.create({ ...payload, status: status ?? "draft" })
      if (files.length) await listings.addPhotos(created.id, files)
      router.push(`/cars/${created.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Saving didn't work. Please try again.")
      setBusy(false)
    }
  }

  if (step === 1) {
    return (
      <>
        <Steps step={1} />
        <CarForm
          formData={car}
          onCustomChange={onCarChange}
          onSubmit={(e) => {
            e.preventDefault()
            setStep(2)
            window.scrollTo({ top: 0 })
          }}
          loading={false}
          submitLabel={editing ? "Back to the listing" : "Continue"}
        />
      </>
    )
  }

  return (
    <>
      {!editing ? <Steps step={2} /> : null}
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_340px]">
        <form
          className="space-y-8"
          onSubmit={(e) => {
            e.preventDefault()
            save(editing ? undefined : "published")
          }}
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-line pb-4">
            <div>
              <p className="t-meta">The car</p>
              <p className="t-card">
                {car.year} {listingName({ manufacturer: car.manufacturer, model: car.model, variant: car.variant })}
              </p>
              <p className="t-body">{[num(Number(car.mileage)) + " km", car.engine, car.transmission].filter(Boolean).join(" · ")}</p>
            </div>
            <button type="button" className="link text-sm" onClick={() => setStep(1)}>
              Change the car
            </button>
          </div>

          <Field label="Asking price (EUR)" hint="What you're asking. Our model's view of it appears alongside.">
            <input className="field" inputMode="numeric" value={seller.asking_price}
              onChange={(e) => setSeller((p) => ({ ...p, asking_price: e.target.value.replace(/\D/g, "").slice(0, 8) }))}
              placeholder="e.g. 21000" required />
          </Field>

          <Field label="One line under the title" hint='The few facts that matter most, e.g. "252 HP 2.0 TFSI, quattro, Matrix LED, full service history".'>
            <input className="field" value={seller.title_line} onChange={set("title_line")} maxLength={160} />
          </Field>

          <div className="grid gap-5 sm:grid-cols-2">
            <Field label="City">
              <input className="field" value={seller.city} onChange={set("city")} maxLength={80} autoComplete="address-level2" />
            </Field>
            <Field label="Country">
              <select className="field" value={seller.country} onChange={set("country")}>
                {COUNTRIES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
              </select>
            </Field>
            <Field label="Body type">
              <select className="field" value={seller.body_type} onChange={set("body_type")}>
                <option value="">Not specified</option>
                {BODIES.map((b) => <option key={b} value={b}>{b}</option>)}
              </select>
            </Field>
            <Field label="Previous owners">
              <input className="field" inputMode="numeric" value={seller.previous_owners}
                onChange={(e) => setSeller((p) => ({ ...p, previous_owners: e.target.value.replace(/\D/g, "").slice(0, 2) }))} />
            </Field>
          </div>

          <Area label="Description" value={seller.description} onChange={set("description")} rows={6}
            hint="The car's story in your own words: how you've used it, why you're selling." />
          <Area label="Highlights" value={seller.highlights} onChange={set("highlights")}
            hint="What makes this car good. One per line works well." />
          <Area label="Equipment" value={seller.equipment} onChange={set("equipment")} hint="Options and packages it has." />
          <Area label="Modifications" value={seller.modifications} onChange={set("modifications")} hint="Leave empty if it's standard." />
          <Area label="Service history" value={seller.service_history} onChange={set("service_history")}
            hint="What was done and when. Receipts and dates build trust." />
          <Area label="Known flaws" value={seller.known_flaws} onChange={set("known_flaws")}
            hint="Scratches, dents, things that need attention. Honesty sells." />

          {!editing ? <PhotoPicker files={files} onChange={setFiles} /> : null}

          {error ? <p role="alert" className="text-sm text-[var(--bad)]">{error}</p> : null}

          <div className="flex flex-wrap gap-3 border-t border-line pt-6">
            {editing ? (
              <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button>
            ) : (
              <>
                <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Publishing…" : "Publish listing"}</button>
                <button type="button" className="btn-ghost" disabled={busy} onClick={() => save("draft")}>Save as draft</button>
              </>
            )}
          </div>
        </form>

        <aside className="lg:sticky lg:top-24 lg:self-start">
          <PricePreview car={car} asking={Number(seller.asking_price) || 0} />
        </aside>
      </div>
    </>
  )
}

function Steps({ step }: { step: 1 | 2 }) {
  return (
    <ol className="mb-6 flex gap-6 text-sm">
      {["The car", "Your listing"].map((label, i) => (
        <li key={label} className={i + 1 === step ? "font-semibold text-ink" : "text-ink3"}>
          {i + 1}. {label}
        </li>
      ))}
    </ol>
  )
}

function Field({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium">{label}</span>
      {children}
      {hint ? <span className="t-meta mt-1 block">{hint}</span> : null}
    </label>
  )
}

function Area({ label, hint, value, onChange, rows = 3 }: {
  label: string; hint?: string; value: string; rows?: number
  onChange: (e: React.ChangeEvent<HTMLTextAreaElement>) => void
}) {
  return (
    <Field label={label} hint={hint}>
      <textarea className="field min-h-[80px] resize-y" rows={rows} value={value} onChange={onChange} maxLength={10000} />
    </Field>
  )
}

// Photos for a new listing: picked here, uploaded right after the listing is created. The first one is the cover.
function PhotoPicker({ files, onChange }: { files: File[]; onChange: (f: File[]) => void }) {
  // one preview address per picked file, released again when the list changes or the form closes
  const previews = useMemo(() => files.map((f) => URL.createObjectURL(f)), [files])
  useEffect(() => () => previews.forEach((u) => URL.revokeObjectURL(u)), [previews])

  return (
    <div>
      <p className="mb-1.5 text-sm font-medium">Photos</p>
      <p className="t-meta mb-3">
        Up to {MAX_PHOTOS}, landscape works best. The first one is the cover. Location data hidden in photos is removed when they&apos;re saved.
      </p>
      {previews.length ? (
        <div className="mb-3 grid grid-cols-3 gap-2 sm:grid-cols-4">
          {previews.map((src, i) => (
            <div key={src} className="relative">
              {/* local previews of the seller's own files, which next/image can't optimise */}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={src} alt={`Photo ${i + 1}`} className="aspect-[3/2] w-full rounded-[var(--radius)] object-cover" />
              <div className="mt-1 flex justify-between text-xs">
                {i === 0 ? <span className="text-ink3">Cover</span> : (
                  <button type="button" className="link" onClick={() => onChange([files[i], ...files.filter((_, j) => j !== i)])}>
                    Make cover
                  </button>
                )}
                <button type="button" className="text-ink3 hover:text-ink" onClick={() => onChange(files.filter((_, j) => j !== i))}>
                  Remove
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : null}
      <label className="btn-ghost inline-block cursor-pointer">
        Add photos
        <input type="file" accept="image/jpeg,image/png,image/webp" multiple className="sr-only"
          onChange={(e) => {
            const picked = Array.from(e.target.files ?? [])
            onChange([...files, ...picked].slice(0, MAX_PHOTOS))
            e.target.value = ""
          }} />
      </label>
    </div>
  )
}

// The model's view of the asking price, re-asked a moment after the price or the car changes.
function PricePreview({ car, asking }: { car: CarFields; asking: number }) {
  const [result, setResult] = useState<PredictionResponse | null>(null)
  const [failed, setFailed] = useState(false)
  const latest = useRef(0)

  useEffect(() => {
    if (!car.manufacturer || !car.model || !car.year || !car.mileage) return
    const id = ++latest.current
    const t = setTimeout(() => {
      predictCar({
        manufacturer: car.manufacturer, model: car.model, variant: car.variant || undefined,
        variant_tier: car.variant_tier === "" ? undefined : Number(car.variant_tier), generation: car.generation || undefined,
        year: Number(car.year), mileage: Number(car.mileage), engine: car.engine || undefined,
        transmission: car.transmission || undefined, drivetrain: car.drivetrain || undefined, fuel_type: car.fuel_type || undefined,
        exterior_color: car.exterior_color || undefined, interior_color: car.interior_color || undefined,
        shape: car.shape || undefined,
        asking_price: asking > 0 ? asking : undefined,
      })
        .then((r) => {
          if (id === latest.current) {
            setResult(r)
            setFailed(false)
          }
        })
        .catch(() => id === latest.current && setFailed(true))
    }, 500)
    return () => clearTimeout(t)
  }, [car, asking])

  return (
    <div className="border-t border-line pt-4 lg:border-t-0 lg:pt-0">
      <p className="t-meta">Our model&apos;s view{result?.market_year ? ` (${result.market_year} market prices)` : ""}</p>
      {failed ? <p className="t-body mt-2">We couldn&apos;t price this car just now.</p> : null}
      {result ? (
        <>
          <p className="t-body mt-1">
            Entry <b className="text-ink">{eur(result.price_range_low)}</b> · typical <b className="text-ink">{eur(result.predicted_price)}</b> ·
            most ask {eur(result.typical_low)} – {eur(result.typical_high)}
          </p>
          <PriceBands
            edges={{ low: result.price_range_low, typicalLow: result.typical_low, typicalHigh: result.typical_high, high: result.price_range_high }}
            marker={result.deal && asking > 0 ? { value: asking, label: "Your price" } : { value: result.predicted_price, label: "Typical" }}
          />
          {result.deal ? (
            <p className={`mt-4 text-[15px] font-semibold ${verdictTone(result.deal.verdict)}`}>
              {VERDICT_TEXT[result.deal.verdict] ?? result.deal.verdict}
              <span className="ml-2 font-normal text-ink3">
                {result.deal.difference_pct > 0 ? "+" : ""}{result.deal.difference_pct.toFixed(1)}% vs the typical price
              </span>
            </p>
          ) : <p className="t-meta mt-4">Enter an asking price to see where it lands.</p>}
          <p className="t-meta mt-4">Buyers see this on your listing too. It&apos;s learned from real European listings.</p>
        </>
      ) : !failed ? <p className="t-body mt-2">Working it out…</p> : null}
    </div>
  )
}

export { verdictTone }
