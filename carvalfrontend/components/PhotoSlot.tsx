import CarSilhouette, { kindForSegment } from "./CarSilhouette"

// A car photo's frame, always 3:2. Without a photo it shows a faint drawing of the car's body
// type, never a broken image. Anything passed as children (a price chip) sits on top.

type Props = {
  src?: string | null
  alt: string
  segment?: string // picks the drawing for the empty slot
  children?: React.ReactNode
}

export default function PhotoSlot({ src, alt, segment, children }: Props) {
  return (
    <div className="photo-slot">
      {src ? (
        // eslint-disable-next-line @next/next/no-img-element -- local files the owner drops in; no optimizer needed
        <img src={src} alt={alt} loading="lazy" draggable={false} />
      ) : (
        <div className="photo-slot-empty">
          <CarSilhouette kind={kindForSegment(segment)} className="w-[46%]" />
        </div>
      )}
      {children}
    </div>
  )
}
