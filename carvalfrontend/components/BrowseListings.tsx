"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { eur, num } from "../lib/format"
import { ListingCard, ListingPage, listingName, listings, photoSrc, VERDICT_TEXT } from "../lib/listings"
import CarCard from "./CarCard"

const SORTS: [string, string][] = [
  ["newest", "Newest"], ["best_deal", "Best deal first"], ["price_low", "Price, low to high"], ["price_high", "Price, high to low"],
]

// Published listings as a grid of the site's car cards: the asking price on the photo, our verdict in the grey line.
export default function BrowseListings() {
  const [q, setQ] = useState("")
  const [query, setQuery] = useState("") // what was last searched, so typing doesn't fire a request per letter
  const [sort, setSort] = useState("newest")
  const [page, setPage] = useState(1)
  const [data, setData] = useState<ListingPage | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let alive = true
    listings
      .browse({ q: query, sort, page })
      .then((d) => {
        if (!alive) return
        setData(d)
        setFailed(false)
      })
      .catch(() => alive && setFailed(true))
    return () => {
      alive = false
    }
  }, [query, sort, page])

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1

  return (
    <>
      <form
        className="mt-6 flex flex-wrap gap-3"
        onSubmit={(e) => {
          e.preventDefault()
          setPage(1)
          setQuery(q.trim())
        }}
      >
        <input className="field max-w-[360px] flex-1" value={q} onChange={(e) => setQ(e.target.value)}
          placeholder="Search a brand or model, e.g. audi a5" aria-label="Search listings" />
        <button type="submit" className="btn-ghost">Search</button>
        <select className="field ml-auto w-auto" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1) }} aria-label="Sort">
          {SORTS.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
      </form>

      {failed ? <p className="t-body mt-10">We couldn&apos;t load the listings just now.</p> : null}
      {data && data.items.length === 0 ? (
        <div className="mt-10">
          <p className="t-body">{query ? `No listings match "${query}".` : "No cars listed yet."}</p>
          <Link href="/sell" className="btn-primary mt-5 inline-block">Sell your car</Link>
        </div>
      ) : null}

      {data && data.items.length ? (
        <>
          <p className="t-meta mt-6">{num(data.total)} {data.total === 1 ? "car" : "cars"}</p>
          <div className="mt-3 grid grid-cols-1 gap-x-6 gap-y-10 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {data.items.map((c) => <Card key={c.id} c={c} />)}
          </div>
          {pages > 1 ? (
            <div className="mt-10 flex items-center gap-4">
              <button type="button" className="btn-ghost" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
              <span className="t-meta">Page {page} of {pages}</span>
              <button type="button" className="btn-ghost" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</button>
            </div>
          ) : null}
        </>
      ) : null}
    </>
  )
}

function Card({ c }: { c: ListingCard }) {
  const facts = c.title_line || [c.engine, `${num(c.mileage)} km`].filter(Boolean).join(", ")
  const verdict = c.verdict ? VERDICT_TEXT[c.verdict] ?? c.verdict : null
  const meta = [c.fair_price ? `Our price ${eur(c.fair_price)}` : null, verdict, c.city].filter(Boolean).join(" · ")
  return (
    <CarCard
      href={`/cars/${c.id}`}
      title={`${c.year} ${listingName(c)}`}
      facts={facts}
      meta={meta}
      chipLabel="Asking"
      chipValue={eur(c.asking_price)}
      photo={c.cover_url ? { src: photoSrc(c.cover_url), credit: null, creditUrl: null } : null}
    />
  )
}
