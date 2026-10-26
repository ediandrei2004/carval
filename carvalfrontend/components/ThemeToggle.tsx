"use client"

import { useSyncExternalStore } from "react"
import { currentTheme, setTheme, Theme, watchColours } from "../lib/theme"

// Sun / moon button: switches between the light and the dark theme and remembers the choice.
export default function ThemeToggle() {
  // null on the server (it can't know the visitor's theme); the real value after hydration
  const theme = useSyncExternalStore<Theme | null>(watchColours, currentTheme, () => null)

  const next: Theme = theme === "light" ? "dark" : "light"
  return (
    <button
      type="button"
      onClick={() => setTheme(next)}
      aria-label={`Switch to ${next} mode`}
      title={`Switch to ${next} mode`}
      className="grid h-9 w-9 place-items-center rounded-md border border-line text-ink2 transition hover:border-ink3 hover:text-ink"
    >
      {theme === "light" ? (
        // moon: go dark
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
        </svg>
      ) : (
        // sun: go light
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </svg>
      )}
    </button>
  )
}
