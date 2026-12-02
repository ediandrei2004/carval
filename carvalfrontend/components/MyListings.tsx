"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { eur, num } from "../lib/format"
import { Listing, listingName, listings, photoSrc, VERDICT_TEXT } from "../lib/listings"
import { verdictTone } from "./ListingForm"
import PhotoSlot from "./PhotoSlot"

const STATUS = { draft: "Draft", published: "Published", sold: "Sold" } as const

// The seller's own listings, drafts included, newest change first.
export default function MyListings() {
  const [rows, setRows] = useState<Listing[] | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let alive = true
    listings.mine().then((r) => alive && setRows(r)).catch(() => alive && setFailed(true))
    return () => {
      alive = false
    }
  }, [])

  if (failed) return <p className="t-body">We couldn&apos;t load your listings just now.</p>
  if (!rows) return <p className="t-body">Loading…</p>
  if (!rows.length) {
    return (
      <div>
        <p className="t-body">You haven&apos;t listed a car yet.</p>
        <Link href="/sell" className="btn-primary mt-5 inline-block">Sell your car</Link>
      </div>
    )
  }

  return (
    <div className="divide-y divide-line border-y border-line">
      {rows.map((l) => (
        <div key={l.id} className="grid grid-cols-[120px_1fr] gap-4 py-4 sm:grid-cols-[160px_1fr_auto] sm:items-center">
          <Link href={`/cars/${l.id}`} aria-label={`Open ${l.year} ${listingName(l)}`}>
            <PhotoSlot src={l.photos[0] ? photoSrc(l.photos[0].url) : null} alt="" />
          </Link>
          <div className="min-w-0">
            <p className="t-meta">{STATUS[l.status]}</p>
            <Link href={`/cars/${l.id}`} className="t-card hover:underline">{l.year} {listingName(l)}</Link>
            <p className="t-body">{num(l.mileage)} km · asking {eur(l.asking_price)}</p>
            {l.valuation.verdict ? (
              <p className={`text-sm font-semibold ${verdictTone(l.valuation.verdict)}`}>
                {VERDICT_TEXT[l.valuation.verdict] ?? l.valuation.verdict}
                {l.valuation.fair_price ? <span className="ml-2 font-normal text-ink3">our price {eur(l.valuation.fair_price)}</span> : null}
              </p>
            ) : null}
          </div>
          <div className="col-span-2 flex gap-3 sm:col-span-1">
            <Link href={`/cars/${l.id}/edit`} className="btn-ghost !px-4 !py-2 text-sm">Edit</Link>
            <Link href={`/cars/${l.id}`} className="btn-ghost !px-4 !py-2 text-sm">View</Link>
          </div>
        </div>
      ))}
    </div>
  )
}
