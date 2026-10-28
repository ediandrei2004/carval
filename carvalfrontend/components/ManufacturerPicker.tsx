"use client"

import { useMemo, useState } from "react"
import BrandLogo from "./BrandLogo"

type Props = {
  label: string
  name: string
  value: string
  options: string[]
  placeholder?: string
  description?: string
  onChange: (name: string, value: string) => void
  disabled?: boolean
}

const TOP_MANUFACTURERS = [
  "Audi",
  "BMW",
  "Mercedes-Benz",
  "Volkswagen",
  "Porsche",
  "Dacia",
  "Renault",
  "Skoda",
]

export default function ManufacturerPicker({
  label,
  name,
  value,
  options,
  placeholder = "Select manufacturer",
  description,
  onChange,
  disabled = false,
}: Props) {
  const [open, setOpen] = useState(false)

  const topManufacturers = useMemo(
    () => TOP_MANUFACTURERS.filter((manufacturer) => options.includes(manufacturer)),
    [options]
  )

  const alphabeticalGroups = useMemo(() => {
    const grouped = new Map<string, string[]>()

    options.forEach((manufacturer) => {
      const letter = manufacturer.charAt(0).toUpperCase()
      const current = grouped.get(letter) ?? []
      current.push(manufacturer)
      grouped.set(letter, current)
    })

    return Array.from(grouped.entries()).sort(([a], [b]) => a.localeCompare(b))
  }, [options])

  function handleSelect(nextValue: string) {
    onChange(name, nextValue)
    setOpen(false)
  }

  return (
    <section className="overflow-hidden border border-line bg-panel">
      <div className="px-6 py-6 md:px-8">
        <p className="eyebrow">{label}</p>
        {description ? <p className="mt-2 text-sm leading-7 text-ink3">{description}</p> : null}

        <button
          type="button"
          disabled={disabled}
          onClick={() => {
            if (!disabled) {
              setOpen((current) => !current)
            }
          }}
          className="mt-5 flex w-full items-center justify-between border border-line bg-ground px-5 py-4 text-left outline-none transition focus-visible:border-accent disabled:cursor-not-allowed disabled:opacity-45"
        >
          <span
            className={
              value ? "flex items-center gap-3 font-display text-lg font-semibold text-ink" : "text-ink3"
            }
          >
            {value ? <BrandLogo make={value} className="h-6 w-6" fallbackClassName="hidden" /> : null}
            {value || placeholder}
          </span>
          <span className="microlabel">{open ? "Close" : "Browse"}</span>
        </button>
      </div>

      <div
        className={`grid transition-[grid-template-rows] duration-300 ease-out ${
          open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"
        }`}
      >
        <div className="overflow-hidden">
          <div className="border-t border-line px-6 py-6 md:px-8">
            <p className="microlabel">Top manufacturers</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {topManufacturers.map((manufacturer) => {
                const active = manufacturer === value

                return (
                  <button
                    key={manufacturer}
                    type="button"
                    onClick={() => handleSelect(manufacturer)}
                    className={`border px-4 py-2 text-sm transition ${
                      active
                        ? "border-ink bg-ink font-semibold text-ground"
                        : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <BrandLogo make={manufacturer} className="h-5 w-5" fallbackClassName="hidden" />
                      {manufacturer}
                    </span>
                  </button>
                )
              })}
            </div>

            <p className="microlabel mt-8">Browse A–Z</p>
            <div className="mt-5 space-y-5">
              {alphabeticalGroups.map(([letter, manufacturers]) => (
                <div
                  key={letter}
                  className="grid gap-3 md:grid-cols-[40px_minmax(0,1fr)] md:items-start"
                >
                  <div className="font-display pt-2 text-sm font-bold text-ink3">{letter}</div>
                  <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
                    {manufacturers.map((manufacturer) => {
                      const active = manufacturer === value

                      return (
                        <button
                          key={manufacturer}
                          type="button"
                          onClick={() => handleSelect(manufacturer)}
                          className={`border px-4 py-3 text-left text-sm transition ${
                            active
                              ? "border-accent bg-accent/10 text-ink"
                              : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
                          }`}
                        >
                          <span className="flex items-center gap-2.5">
                            <BrandLogo make={manufacturer} className="h-5 w-5" fallbackClassName="hidden" />
                            {manufacturer}
                          </span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
