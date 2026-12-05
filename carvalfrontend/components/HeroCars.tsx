"use client"

import Link from "next/link"
import { useEffect, useState } from "react"

// The home page's big photo, Cars & Bids style: one hero car's photos (outside, inside, details), or, while
// no listing has photos, the featured cars one by one. Each slide links to its car. It moves on by itself every few seconds, stops while
// the pointer or keyboard focus is on it, and never moves on its own for people who asked for less motion.

export type HeroSlide = {
  key: string
  href: string
  title: string // "2017 Audi A5"
  alt?: string // the photo's description, when it differs from the title ("2017 Audi A5, photo 2")
  facts: string // one line under the title
  chipLabel: string // "Asking" / "Fair price"
  chipValue: string
  note?: string | null // a verdict or a short line after the chip, e.g. "Fair price by our model"
  photo: { src: string; credit: string | null; creditUrl: string | null }
}

const EVERY_MS = 7000

export default function HeroCars({ slides, unit = "car" }: { slides: HeroSlide[]; unit?: "car" | "photo" }) {
  const [shown, setShown] = useState(0)
  const [paused, setPaused] = useState(false)

  useEffect(() => {
    if (paused || slides.length < 2) return
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return
    const t = window.setTimeout(() => setShown((i) => (i + 1) % slides.length), EVERY_MS)
    return () => window.clearTimeout(t)
  }, [shown, paused, slides.length])

  if (!slides.length) return null
  const s = slides[shown]
  const go = (step: number) => setShown((i) => (i + step + slides.length) % slides.length)

  return (
    <div
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <Link href={s.href} className="hero-photo group block" aria-label={s.title}>
        {/* every photo stays mounted so switching is a fade, not a reload */}
        {slides.map((x, i) => (
          // eslint-disable-next-line @next/next/no-img-element -- local files and our API's uploads, already sized
          <img
            key={x.key}
            src={x.photo.src}
            alt={i === shown ? (x.alt ?? x.title) : ""}
            className={i === shown ? "opacity-100" : "opacity-0"}
            loading={i === 0 ? "eager" : "lazy"}
            draggable={false}
          />
        ))}
        <p className="photo-chip">
          <span>{s.chipLabel}</span>
          <b>{s.chipValue}</b>
        </p>
      </Link>

      <div className="mt-3 flex items-start gap-4">
        <div className="min-w-0 flex-1">
          <h2 className="t-card">
            <Link href={s.href} className="hover:underline hover:underline-offset-[3px]">{s.title}</Link>
          </h2>
          <p className="t-body mt-0.5 truncate">{s.facts}</p>
          {s.note || s.photo.credit ? (
            <p className="t-meta mt-1">
              {s.note}
              {s.note && s.photo.credit ? " · " : ""}
              {s.photo.credit ? (
                <>
                  Photo:{" "}
                  {s.photo.creditUrl ? (
                    <a href={s.photo.creditUrl} target="_blank" rel="noreferrer" className="underline underline-offset-2">
                      {s.photo.credit}
                    </a>
                  ) : (
                    s.photo.credit
                  )}
                </>
              ) : null}
            </p>
          ) : null}
        </div>
        {slides.length > 1 ? (
          <div className="flex shrink-0 items-center gap-1">
            <button type="button" className="icon-btn" aria-label={`Previous ${unit}`} onClick={() => go(-1)}>
              <Arrow flip />
            </button>
            <span className="t-meta w-12 text-center tabular-nums" aria-live="polite">
              {shown + 1} / {slides.length}
            </span>
            <button type="button" className="icon-btn" aria-label={`Next ${unit}`} onClick={() => go(1)}>
              <Arrow />
            </button>
          </div>
        ) : null}
      </div>
    </div>
  )
}

function Arrow({ flip = false }: { flip?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={flip ? { transform: "scaleX(-1)" } : undefined}>
      <path d="M9 6l6 6-6 6" />
    </svg>
  )
}
