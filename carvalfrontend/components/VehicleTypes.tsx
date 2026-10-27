"use client"

import Link from "next/link"
import { useRef } from "react"
import { num } from "../lib/format"
import CarSilhouette, { BodyKind } from "./CarSilhouette"

// "Vehicle types" row: one card per body type with our drawn side view and how many cars of that
// type we have, scrolling sideways (arrows on desktop, swipe on phones).

type VehicleType = { kind: string; label: string; count: number }

export default function VehicleTypes({ types }: { types: VehicleType[] }) {
  const row = useRef<HTMLDivElement>(null)
  const scroll = (dir: 1 | -1) => row.current?.scrollBy({ left: dir * 520, behavior: "smooth" })

  return (
    <div className="relative">
      <div ref={row} className="flex snap-x gap-4 overflow-x-auto scroll-smooth pb-2 [scrollbar-width:none]">
        {types.map((t) => (
          <Link
            key={t.kind}
            href={`/showroom?type=${t.kind}`}
            className="group w-52 shrink-0 snap-start rounded-xl border border-line bg-panel px-5 pb-5 pt-6 text-center transition hover:border-accent"
          >
            <CarSilhouette
              kind={t.kind as BodyKind}
              className="mx-auto w-40 text-ink2 transition group-hover:text-accent"
            />
            <p className="mt-4 font-semibold">{t.label}</p>
            <p className="text-sm text-ink3">{num(t.count)} cars</p>
          </Link>
        ))}
      </div>
      <div className="mt-3 hidden justify-end gap-2 md:flex">
        <button
          type="button"
          onClick={() => scroll(-1)}
          aria-label="Scroll vehicle types left"
          className="grid h-9 w-9 place-items-center rounded-full border border-line bg-panel text-ink2 transition hover:border-ink3 hover:text-ink"
        >
          ‹
        </button>
        <button
          type="button"
          onClick={() => scroll(1)}
          aria-label="Scroll vehicle types right"
          className="grid h-9 w-9 place-items-center rounded-full border border-line bg-panel text-ink2 transition hover:border-ink3 hover:text-ink"
        >
          ›
        </button>
      </div>
    </div>
  )
}
