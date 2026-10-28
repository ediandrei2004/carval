import { LOGO_SLUGS } from "../lib/brandLogos"

// A brand's logo, drawn in the current text colour so it matches the light / dark theme (the SVG
// is used as a mask over a block of `currentColor`). Brands without a logo show their name in the
// display font instead, so nothing ever looks broken.

export function brandSlug(make: string): string {
  return make.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "")
}

export function hasLogo(make: string): boolean {
  return LOGO_SLUGS.has(brandSlug(make))
}

type Props = {
  make: string
  className?: string // size and colour of the logo, e.g. "h-10 w-10 text-ink"
  fallbackClassName?: string // style of the name when there is no logo
}

export default function BrandLogo({ make, className = "h-8 w-8", fallbackClassName = "font-display font-bold" }: Props) {
  if (!hasLogo(make)) return <span className={fallbackClassName}>{make}</span>
  const url = `url(/logos/${brandSlug(make)}.svg)`
  return (
    <span
      role="img"
      aria-label={make}
      className={`inline-block shrink-0 bg-current ${className}`}
      style={{
        maskImage: url,
        WebkitMaskImage: url,
        maskSize: "contain",
        WebkitMaskSize: "contain",
        maskRepeat: "no-repeat",
        WebkitMaskRepeat: "no-repeat",
        maskPosition: "center",
        WebkitMaskPosition: "center",
      }}
    />
  )
}
