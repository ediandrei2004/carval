// Light / dark theme and accent colour, stored per visitor. app/layout.tsx applies the saved
// choice before the first paint; these helpers change it afterwards.

export type Theme = "light" | "dark"

export const ACCENTS = ["orange", "green", "blue", "red", "yellow"] as const
export type Accent = (typeof ACCENTS)[number]

export function currentTheme(): Theme {
  return document.documentElement.dataset.theme === "light" ? "light" : "dark"
}

export function setTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme
  try {
    localStorage.setItem("carval-theme", theme)
  } catch {
    // private mode / blocked storage: the switch still works for this visit
  }
}

export function currentAccent(): Accent {
  const a = document.documentElement.dataset.accent
  return (ACCENTS as readonly string[]).includes(a ?? "") ? (a as Accent) : "orange"
}

export function setAccent(accent: Accent) {
  document.documentElement.dataset.accent = accent
  try {
    localStorage.setItem("carval-accent", accent)
  } catch {
    // see setTheme
  }
}

/** Calls `onChange` whenever the theme or accent changes (canvas charts redraw with it). */
export function watchColours(onChange: () => void): () => void {
  const obs = new MutationObserver(onChange)
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "data-accent"] })
  return () => obs.disconnect()
}
