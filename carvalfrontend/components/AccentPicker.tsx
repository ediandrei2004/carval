"use client"

import { useSyncExternalStore } from "react"
import { Accent, ACCENTS, currentAccent, setAccent, watchColours } from "../lib/theme"

// TEMPORARY: a floating picker to compare accent colours on the real pages while we choose one.
// Remove it (and the non-chosen accents in globals.css) once the colour is decided.
export default function AccentPicker() {
  const accent = useSyncExternalStore<Accent | null>(watchColours, currentAccent, () => null)

  return (
    <div className="fixed bottom-4 left-4 z-50 flex items-center gap-2 rounded-lg border border-line bg-panel px-3 py-2 shadow-lg">
      <span className="text-xs text-ink3">Accent</span>
      {ACCENTS.map((a) => (
        <button
          key={a}
          type="button"
          onClick={() => setAccent(a)}
          aria-label={`${a} accent`}
          aria-pressed={accent === a}
          title={a}
          data-accent-swatch={a}
          className={`h-6 w-6 rounded-full border-2 transition ${accent === a ? "border-ink" : "border-transparent"}`}
        />
      ))}
    </div>
  )
}
