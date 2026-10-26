// Money and number formatting, one style across the site.

/** 6200 → "€6,200" */
export function eur(n: number): string {
  return `€${Math.round(n).toLocaleString("en-US")}`
}

/** 16700 → "€16.7k", 125000 → "€125k", 950 → "€950" */
export function eurK(n: number): string {
  if (n < 1000) return eur(n)
  const k = n / 1000
  return `€${k >= 100 ? Math.round(k) : k.toFixed(1).replace(/\.0$/, "")}k`
}

/** 190000 → "190,000" */
export function num(n: number): string {
  return Math.round(n).toLocaleString("en-US")
}
