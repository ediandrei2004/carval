import Link from "next/link"
import PhotoSlot from "./PhotoSlot"

// The site's car card: a photo, a bold title, one line of facts, one grey line. The chip on the
// photo is always a price of ours (a valuation site has no bids or timers). The whole card is one link.

type Props = {
  href: string
  title: string // "2021 Audi RS 6 Avant"
  facts: string // "4.0L V8 petrol, 600 HP, quattro, 45,000 km"
  meta: string // the grey line
  chipLabel: string // "Fair price"
  chipValue: string // "€108,200"
  segment?: string
  photo?: { src: string; credit: string | null; creditUrl: string | null } | null
}

export default function CarCard({ href, title, facts, meta, chipLabel, chipValue, segment, photo }: Props) {
  return (
    <article className="car-card">
      <PhotoSlot src={photo?.src} alt={title} segment={segment}>
        <p className="photo-chip">
          <span>{chipLabel}</span>
          <b>{chipValue}</b>
        </p>
      </PhotoSlot>
      <h3 className="t-card">
        <Link href={href} className="car-card-link">
          {title}
        </Link>
      </h3>
      <p className="t-body">{facts}</p>
      <p className="t-meta">{meta}</p>
      {photo?.credit ? (
        <p className="t-meta">
          Photo:{" "}
          {photo.creditUrl ? (
            <a href={photo.creditUrl} target="_blank" rel="noreferrer">
              {photo.credit}
            </a>
          ) : (
            photo.credit
          )}
        </p>
      ) : null}
    </article>
  )
}
