"use client"

import { useMemo, useState } from "react"

type Props = {
  label: string
  name: string
  manufacturer: string
  value: string
  options: string[]
  placeholder?: string
  description?: string
  onChange: (name: string, value: string) => void
  disabled?: boolean
}

// performance versions (M3, RS 5, C 63 AMG) are picked in the next step, so only model lines here
const FEATURED_MODEL_FAMILIES: Record<string, string[]> = {
  Audi: ["A3", "A4", "A5", "A6", "Q3", "Q5", "Q7", "Q8"],
  BMW: ["1 Series", "3 Series", "5 Series", "X1", "X3", "X5", "4 Series", "7 Series"],
  "Mercedes-Benz": ["A-Class", "C-Class", "E-Class", "S-Class", "GLC", "GLE", "G-Class", "CLA"],
  Toyota: ["Corolla", "Camry", "RAV4", "Land Cruiser", "Yaris", "Prius", "Hilux", "Supra"],
  Volkswagen: ["Golf", "Passat", "Arteon", "Tiguan", "Touareg", "Polo", "Jetta", "ID.4"],
  Porsche: ["911", "Cayenne", "Macan", "Panamera", "Taycan", "718 Boxster/Cayman"],
}

export default function ModelPicker({
  label,
  name,
  manufacturer,
  value,
  options,
  placeholder = "Select model",
  description,
  onChange,
  disabled = false,
}: Props) {
  const [open, setOpen] = useState(false)

  const featuredFamilies = useMemo(() => {
    const preferred = FEATURED_MODEL_FAMILIES[manufacturer] ?? []
    const featured = preferred.filter((family) => options.includes(family))

    if (featured.length > 0) {
      return featured
    }

    return options.slice(0, 8)
  }, [manufacturer, options])

  const alphabeticalGroups = useMemo(() => {
    const grouped = new Map<string, string[]>()

    options.forEach((family) => {
      const letter = family.charAt(0).toUpperCase()
      const current = grouped.get(letter) ?? []
      current.push(family)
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
              value ? "font-display text-lg font-semibold text-ink" : "text-ink3"
            }
          >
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
            <p className="microlabel">
              {manufacturer ? `${manufacturer} models` : "Models"}
            </p>

            <div className="mt-4 flex flex-wrap gap-2">
              {featuredFamilies.map((family) => {
                const active = family === value

                return (
                  <button
                    key={family}
                    type="button"
                    onClick={() => handleSelect(family)}
                    className={`border px-4 py-2 text-sm transition ${
                      active
                        ? "border-ink bg-ink font-semibold text-ground"
                        : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
                    }`}
                  >
                    {family}
                  </button>
                )
              })}
            </div>

            <p className="microlabel mt-8">Browse all models</p>
            <div className="mt-5 space-y-5">
              {alphabeticalGroups.map(([letter, families]) => (
                <div
                  key={letter}
                  className="grid gap-3 md:grid-cols-[40px_minmax(0,1fr)] md:items-start"
                >
                  <div className="font-display pt-2 text-sm font-bold text-ink3">{letter}</div>
                  <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
                    {families.map((family) => {
                      const active = family === value

                      return (
                        <button
                          key={family}
                          type="button"
                          onClick={() => handleSelect(family)}
                          className={`border px-4 py-3 text-left text-sm transition ${
                            active
                              ? "border-accent bg-accent/10 text-ink"
                              : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
                          }`}
                        >
                          {family}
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
