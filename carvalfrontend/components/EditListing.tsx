"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { Listing, listings } from "../lib/listings"
import ListingForm from "./ListingForm"
import PhotoManager from "./PhotoManager"

// Editing a listing: its details (the same form as selling) and its photos.
export default function EditListing({ id }: { id: string }) {
  const [listing, setListing] = useState<Listing | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let alive = true
    listings.get(id).then((l) => alive && setListing(l)).catch(() => alive && setFailed(true))
    return () => {
      alive = false
    }
  }, [id])

  if (failed || (listing && !listing.is_owner)) {
    return (
      <>
        <h1 className="t-display">Listing not found</h1>
        <p className="t-body mt-2">You can only edit your own listings.</p>
        <Link href="/my-listings" className="link mt-6 inline-block">My listings</Link>
      </>
    )
  }
  if (!listing) return <p className="t-body">Loading the listing…</p>

  return (
    <>
      <h1 className="t-display">Edit your listing</h1>
      <p className="t-body mb-8 mt-2">
        Changing the car or the price prices it again. <Link href={`/cars/${listing.id}`} className="link">Back to the listing</Link>
      </p>
      <ListingForm existing={listing} />
      <PhotoManager listingId={listing.id} initial={listing.photos} />
    </>
  )
}
