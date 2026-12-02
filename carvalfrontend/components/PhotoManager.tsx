"use client"

import { useState } from "react"
import { listings, Photo, photoSrc } from "../lib/listings"

const MAX_PHOTOS = 30

// An existing listing's photos: add more, remove one, or choose the cover. Every change is saved straight away.
export default function PhotoManager({ listingId, initial }: { listingId: number; initial: Photo[] }) {
  const [photos, setPhotos] = useState<Photo[]>(initial)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")

  async function run(task: () => Promise<Photo[]>) {
    setBusy(true)
    setError("")
    try {
      setPhotos(await task())
    } catch (err) {
      setError(err instanceof Error ? err.message : "That didn't work. Please try again.")
    }
    setBusy(false)
  }

  const add = (files: File[]) => run(async () => [...photos, ...(await listings.addPhotos(listingId, files))])
  const remove = (photo: Photo) => run(async () => {
    await listings.removePhoto(listingId, photo.id)
    return photos.filter((p) => p.id !== photo.id)
  })
  const makeCover = (photo: Photo) => run(() => listings.reorderPhotos(listingId, [photo.id, ...photos.filter((p) => p.id !== photo.id).map((p) => p.id)]))

  return (
    <section className="mt-12 border-t border-line pt-8">
      <h2 className="t-title">Photos</h2>
      <p className="t-meta mb-4 mt-1">
        {photos.length} of {MAX_PHOTOS}. The first one is the cover. Changes are saved straight away.
      </p>
      {photos.length ? (
        <div className="mb-4 grid grid-cols-3 gap-2 sm:grid-cols-5">
          {photos.map((p, i) => (
            <div key={p.id}>
              {/* eslint-disable-next-line @next/next/no-img-element -- photos served by our API, already resized */}
              <img src={photoSrc(p.url)} alt={`Photo ${i + 1}`} className="aspect-[3/2] w-full rounded-[var(--radius)] object-cover" />
              <div className="mt-1 flex justify-between text-xs">
                {i === 0 ? <span className="text-ink3">Cover</span> : (
                  <button type="button" className="link" disabled={busy} onClick={() => makeCover(p)}>Make cover</button>
                )}
                <button type="button" className="text-ink3 hover:text-ink" disabled={busy} onClick={() => remove(p)}>Remove</button>
              </div>
            </div>
          ))}
        </div>
      ) : null}
      {photos.length < MAX_PHOTOS ? (
        <label className={`btn-ghost inline-block cursor-pointer ${busy ? "pointer-events-none opacity-50" : ""}`}>
          {busy ? "Uploading…" : "Add photos"}
          <input type="file" accept="image/jpeg,image/png,image/webp" multiple className="sr-only" disabled={busy}
            onChange={(e) => {
              const picked = Array.from(e.target.files ?? []).slice(0, MAX_PHOTOS - photos.length)
              e.target.value = ""
              if (picked.length) add(picked)
            }} />
        </label>
      ) : null}
      {error ? <p role="alert" className="mt-3 text-sm text-[var(--bad)]">{error}</p> : null}
    </section>
  )
}
