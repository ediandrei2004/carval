// Hand-drawn side views of body types, facing right (viewBox 0 0 120 48). Outline style in the
// current text colour, so they follow the light / dark theme. Drawn for CarVal, no licence needed.

export type BodyKind =
  | "hatchback" | "sedan" | "estate" | "coupe" | "convertible"
  | "suv" | "mpv" | "van" | "pickup" | "supercar"

const SHAPES: Record<BodyKind, { body: string; window: string; wheels: [number, number] }> = {
  hatchback: {
    body: "M8.0 36.0 L7.5 27.0 L10.0 21.0 L24.0 13.5 L60.0 13.0 L77.0 21.5 L103.0 24.5 L111.0 27.0 L112.5 33.0 L111.0 36.0 L96.8 36.0 L96.5 33.7 L95.6 31.6 L94.2 29.8 L92.4 28.4 L90.3 27.5 L88.0 27.2 L85.7 27.5 L83.6 28.4 L81.8 29.8 L80.4 31.6 L79.5 33.7 L79.2 36.0 L38.8 36.0 L38.5 33.7 L37.6 31.6 L36.2 29.8 L34.4 28.4 L32.3 27.5 L30.0 27.2 L27.7 27.5 L25.6 28.4 L23.8 29.8 L22.4 31.6 L21.5 33.7 L21.2 36.0 Z",
    window: "M14.0 21.5 L26.0 15.5 L58.0 15.2 L72.0 21.8 Z",
    wheels: [30, 88],
  },
  sedan: {
    body: "M6.0 36.0 L5.5 28.0 L8.0 25.0 L24.0 23.0 L36.0 14.0 L66.0 13.5 L82.0 22.0 L106.0 24.5 L113.0 27.0 L114.0 33.0 L112.5 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L36.8 36.0 L36.5 33.7 L35.6 31.6 L34.2 29.8 L32.4 28.4 L30.3 27.5 L28.0 27.2 L25.7 27.5 L23.6 28.4 L21.8 29.8 L20.4 31.6 L19.5 33.7 L19.2 36.0 Z",
    window: "M30.0 22.5 L38.0 15.8 L64.0 15.5 L77.0 22.3 Z",
    wheels: [28, 90],
  },
  estate: {
    body: "M6.0 36.0 L5.5 26.0 L7.0 17.0 L10.0 14.0 L66.0 13.5 L82.0 22.0 L106.0 24.5 L113.0 27.0 L114.0 33.0 L112.5 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L36.8 36.0 L36.5 33.7 L35.6 31.6 L34.2 29.8 L32.4 28.4 L30.3 27.5 L28.0 27.2 L25.7 27.5 L23.6 28.4 L21.8 29.8 L20.4 31.6 L19.5 33.7 L19.2 36.0 Z",
    window: "M9.0 21.5 L11.0 16.0 L64.0 15.5 L77.0 22.3 Z",
    wheels: [28, 90],
  },
  coupe: {
    body: "M6.0 36.0 L5.5 29.0 L9.0 26.0 L22.0 23.5 L40.0 15.0 L62.0 14.5 L80.0 23.0 L106.0 25.5 L113.5 28.0 L114.5 33.0 L113.0 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L36.8 36.0 L36.5 33.7 L35.6 31.6 L34.2 29.8 L32.4 28.4 L30.3 27.5 L28.0 27.2 L25.7 27.5 L23.6 28.4 L21.8 29.8 L20.4 31.6 L19.5 33.7 L19.2 36.0 Z",
    window: "M30.0 23.0 L42.0 16.8 L60.0 16.5 L75.0 23.2 Z",
    wheels: [28, 90],
  },
  convertible: {
    body: "M6.0 36.0 L5.5 29.0 L9.0 26.0 L40.0 24.5 L52.0 23.5 L66.0 16.5 L70.0 17.0 L78.0 24.0 L106.0 25.5 L113.5 28.0 L114.5 33.0 L113.0 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L36.8 36.0 L36.5 33.7 L35.6 31.6 L34.2 29.8 L32.4 28.4 L30.3 27.5 L28.0 27.2 L25.7 27.5 L23.6 28.4 L21.8 29.8 L20.4 31.6 L19.5 33.7 L19.2 36.0 Z",
    window: "",
    wheels: [28, 90],
  },
  suv: {
    body: "M5.0 36.0 L4.5 24.0 L7.0 12.0 L12.0 9.5 L70.0 9.5 L84.0 19.0 L107.0 21.5 L114.0 24.0 L115.0 32.0 L113.5 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L36.8 36.0 L36.5 33.7 L35.6 31.6 L34.2 29.8 L32.4 28.4 L30.3 27.5 L28.0 27.2 L25.7 27.5 L23.6 28.4 L21.8 29.8 L20.4 31.6 L19.5 33.7 L19.2 36.0 Z",
    window: "M9.0 18.5 L13.0 12.0 L68.0 12.0 L79.0 19.5 Z",
    wheels: [28, 90],
  },
  mpv: {
    body: "M6.0 36.0 L5.5 22.0 L8.0 11.0 L14.0 8.5 L62.0 8.5 L84.0 19.5 L105.0 22.5 L112.0 25.5 L113.0 33.0 L111.5 36.0 L96.8 36.0 L96.5 33.7 L95.6 31.6 L94.2 29.8 L92.4 28.4 L90.3 27.5 L88.0 27.2 L85.7 27.5 L83.6 28.4 L81.8 29.8 L80.4 31.6 L79.5 33.7 L79.2 36.0 L36.8 36.0 L36.5 33.7 L35.6 31.6 L34.2 29.8 L32.4 28.4 L30.3 27.5 L28.0 27.2 L25.7 27.5 L23.6 28.4 L21.8 29.8 L20.4 31.6 L19.5 33.7 L19.2 36.0 Z",
    window: "M10.0 17.5 L15.0 11.0 L60.0 11.0 L78.0 19.5 Z",
    wheels: [28, 88],
  },
  van: {
    body: "M4.0 36.0 L4.0 9.0 L6.0 6.0 L76.0 6.0 L92.0 18.0 L108.0 21.0 L114.0 24.5 L115.0 33.0 L113.5 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L32.8 36.0 L32.5 33.7 L31.6 31.6 L30.2 29.8 L28.4 28.4 L26.3 27.5 L24.0 27.2 L21.7 27.5 L19.6 28.4 L17.8 29.8 L16.4 31.6 L15.5 33.7 L15.2 36.0 Z",
    window: "M70.0 9.0 L78.0 9.0 L90.0 19.0 L70.0 19.0 Z",
    wheels: [24, 90],
  },
  pickup: {
    body: "M4.0 36.0 L4.0 22.0 L48.0 22.0 L48.0 12.0 L52.0 9.5 L70.0 9.5 L82.0 19.0 L106.0 21.5 L114.0 24.5 L115.0 33.0 L113.5 36.0 L98.8 36.0 L98.5 33.7 L97.6 31.6 L96.2 29.8 L94.4 28.4 L92.3 27.5 L90.0 27.2 L87.7 27.5 L85.6 28.4 L83.8 29.8 L82.4 31.6 L81.5 33.7 L81.2 36.0 L34.8 36.0 L34.5 33.7 L33.6 31.6 L32.2 29.8 L30.4 28.4 L28.3 27.5 L26.0 27.2 L23.7 27.5 L21.6 28.4 L19.8 29.8 L18.4 31.6 L17.5 33.7 L17.2 36.0 Z",
    window: "M52.0 19.0 L54.0 12.0 L68.0 12.0 L77.0 19.5 Z",
    wheels: [26, 90],
  },
  supercar: {
    body: "M5.0 36.0 L4.5 27.0 L14.0 24.5 L42.0 21.0 L56.0 15.5 L70.0 15.5 L90.0 24.5 L108.0 27.5 L115.0 30.0 L115.5 34.0 L114.0 36.0 L100.8 36.0 L100.5 33.7 L99.6 31.6 L98.2 29.8 L96.4 28.4 L94.3 27.5 L92.0 27.2 L89.7 27.5 L87.6 28.4 L85.8 29.8 L84.4 31.6 L83.5 33.7 L83.2 36.0 L34.8 36.0 L34.5 33.7 L33.6 31.6 L32.2 29.8 L30.4 28.4 L28.3 27.5 L26.0 27.2 L23.7 27.5 L21.6 28.4 L19.8 29.8 L18.4 31.6 L17.5 33.7 L17.2 36.0 Z",
    window: "M46.0 21.8 L57.0 17.2 L68.0 17.2 L82.0 23.5 Z",
    wheels: [26, 92],
  },
}

/** Our segments (data/reference/model_lines.csv) → the body type that draws them best. */
export function kindForSegment(segment: string | null | undefined): BodyKind {
  const s = (segment ?? "").toUpperCase()
  if (s.startsWith("SUV")) return "suv"
  if (s === "MPV") return "mpv"
  if (s === "VAN") return "van"
  if (s === "PICKUP") return "pickup"
  if (s === "SUPER") return "supercar"
  if (s === "SPORTS" || s === "GT") return "coupe"
  if (s === "D" || s === "E" || s === "F") return "sedan"
  return "hatchback"
}

type Props = {
  kind: BodyKind
  className?: string
  title?: string
}

export default function CarSilhouette({ kind, className, title }: Props) {
  const s = SHAPES[kind]
  return (
    <svg viewBox="0 0 120 48" className={className} role={title ? "img" : undefined} aria-hidden={title ? undefined : true}>
      {title ? <title>{title}</title> : null}
      <g fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round">
        <path d={s.body} />
        {s.window ? <path d={s.window} fill="currentColor" fillOpacity="0.12" strokeWidth="1.4" /> : null}
        {s.wheels.map((x) => (
          <g key={x}>
            <circle cx={x} cy="37" r="6.6" />
            <circle cx={x} cy="37" r="2.2" fill="currentColor" stroke="none" />
          </g>
        ))}
      </g>
    </svg>
  )
}
