"use client"

import { useMemo, useState } from "react"
import BrandLogo from "./BrandLogo"
import Collapse from "./Collapse"
import FormStep, { chip } from "./FormStep"

type Props = {
  n: number
  value: string
  options: string[]
  onChange: (value: string) => void
}

const TOP_MANUFACTURERS = ["Audi", "BMW", "Mercedes-Benz", "Volkswagen", "Porsche", "Dacia", "Renault", "Skoda"]

// Opens by itself while no brand is picked, then folds down to the chosen brand with a "Change" button.
export default function ManufacturerPicker({ n, value, options, onChange }: Props) {
  const [open, setOpen] = useState(!value)

  const top = useMemo(() => TOP_MANUFACTURERS.filter((m) => options.includes(m)), [options])
  const groups = useMemo(() => {
    const grouped = new Map<string, string[]>()
    options.forEach((m) => {
      const letter = m.charAt(0).toUpperCase()
      grouped.set(letter, [...(grouped.get(letter) ?? []), m])
    })
    return Array.from(grouped.entries()).sort(([a], [b]) => a.localeCompare(b))
  }, [options])

  function pick(next: string) {
    onChange(next)
    setOpen(false)
  }

  return (
    <FormStep n={n} title="Which brand?" done={Boolean(value)}>
      <Collapse open={Boolean(value)}>
        <div className="flex items-center justify-between gap-3">
          <span className="flex items-center gap-3 text-lg font-semibold">
            {value ? <BrandLogo make={value} className="h-7 w-7" fallbackClassName="hidden" /> : null}
            {value}
          </span>
          <button
            type="button"
            aria-expanded={open}
            onClick={() => setOpen((o) => !o)}
            className="text-sm font-medium text-accent underline-offset-4 hover:underline"
          >
            {open ? "Close" : "Change"}
          </button>
        </div>
      </Collapse>

      <Collapse open={open}>
        <div className={value ? "mt-4 border-t border-line pt-4" : ""}>
          {options.length === 0 ? <p className="text-sm text-ink3">Loading brands…</p> : null}

          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {top.map((m) => (
              <button
                key={m}
                type="button"
                aria-pressed={m === value}
                onClick={() => pick(m)}
                className={`flex flex-col items-center justify-center gap-2 rounded-lg border px-3 py-4 text-sm transition ${
                  m === value ? "border-accent bg-accent/15 font-semibold text-accent" : "border-line bg-ground text-ink2 hover:border-ink3 hover:text-ink"
                }`}
              >
                <BrandLogo make={m} className="h-8 w-8" fallbackClassName="hidden" />
                {m}
              </button>
            ))}
          </div>

          {options.length ? <p className="mt-5 text-sm font-medium text-ink2">All brands, A to Z</p> : null}
          <div className="mt-2 max-h-[340px] space-y-3 overflow-y-auto pr-1">
            {groups.map(([letter, makes]) => (
              <div key={letter} className="grid grid-cols-[24px_minmax(0,1fr)] items-start gap-2">
                <span className="pt-2 text-sm font-bold text-ink3">{letter}</span>
                <div className="flex flex-wrap gap-2">
                  {makes.map((m) => (
                    <button key={m} type="button" aria-pressed={m === value} onClick={() => pick(m)} className={chip(m === value)}>
                      {m}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </Collapse>
    </FormStep>
  )
}
