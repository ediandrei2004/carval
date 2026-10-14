"use client"

import { useMemo } from "react"

export type VariantOption = {
  name: string
  tier: number
  level: string
  listings: number
}

type Props = {
  modelLine: string
  value: string
  options: VariantOption[]
  onSelect: (variant: VariantOption) => void
  disabled?: boolean
}

const LEVEL_LABELS: Record<number, string> = {
  0: "Standard",
  1: "Sport",
  2: "Performance",
  3: "Halo",
}

// Below this many listings the model has seen few cars of that version.
const THIN_DATA = 30

export default function VariantPicker({ modelLine, value, options, onSelect, disabled = false }: Props) {
  const groups = useMemo(() => {
    const byTier = new Map<number, VariantOption[]>()
    options.forEach((option) => {
      const current = byTier.get(option.tier) ?? []
      current.push(option)
      byTier.set(option.tier, current)
    })
    return Array.from(byTier.entries()).sort(([a], [b]) => a - b)
  }, [options])

  return (
    <section className="border border-line bg-panel px-6 py-6 md:px-8">
      <p className="eyebrow">Version</p>
      <p className="mt-2 text-sm leading-7 text-ink3">
        {modelLine
          ? `Which ${modelLine}? Performance versions are priced as different cars. Trim packages like S line or M Sport don't count here.`
          : "Pick a model first."}
      </p>

      {disabled || options.length === 0 ? null : (
        <div className="mt-5 space-y-5">
          {groups.map(([tier, variants]) => (
            <div key={tier} className="grid gap-3 md:grid-cols-[120px_minmax(0,1fr)] md:items-start">
              <div className={`microlabel pt-2 ${tier >= 2 ? "text-accent" : ""}`}>{LEVEL_LABELS[tier] ?? `Tier ${tier}`}</div>
              <div className="flex flex-wrap gap-2">
                {variants.map((variant) => {
                  const active = variant.name === value
                  return (
                    <button
                      key={variant.name}
                      type="button"
                      onClick={() => onSelect(variant)}
                      title={variant.listings < THIN_DATA ? `Only ${variant.listings} listings of this version in our data` : undefined}
                      className={`border px-4 py-2 text-sm transition ${
                        active
                          ? "border-ink bg-ink font-semibold text-ground"
                          : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
                      }`}
                    >
                      {variant.name}
                      {variant.listings < THIN_DATA ? <span className="ml-2 text-ink3">·</span> : null}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
          <p className="text-xs text-ink3">· = few cars of this version in our data, so the estimate is less certain.</p>
        </div>
      )}
    </section>
  )
}
