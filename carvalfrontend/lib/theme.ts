// Light / dark theme, stored per visitor. app/layout.tsx applies the saved
// choice before the first paint; these helpers change it afterwards.

export type Theme = "light" | "dark"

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

/** Calls `onChange` whenever the theme changes (canvas charts redraw with it). */
export function watchColours(onChange: () => void): () => void {
  const obs = new MutationObserver(onChange)
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] })
  return () => obs.disconnect()
}
