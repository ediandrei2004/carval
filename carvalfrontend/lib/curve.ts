import type { CurvePoint } from "./api"

/** Price at any mileage, read linearly between the curve's points (clamped at its ends).
 * Plain module so server pages and client charts can both use it. */
export function interpolate(points: CurvePoint[], km: number): number {
  if (points.length === 0) return 0
  if (km <= points[0].mileage) return points[0].price
  const last = points[points.length - 1]
  if (km >= last.mileage) return last.price

  for (let i = 1; i < points.length; i++) {
    if (km <= points[i].mileage) {
      const a = points[i - 1]
      const b = points[i]
      const t = (km - a.mileage) / (b.mileage - a.mileage)
      return a.price + (b.price - a.price) * t
    }
  }
  return last.price
}
