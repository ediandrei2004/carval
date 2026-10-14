"use client"

import { useMemo, useRef, useState } from "react"
import type { ModelLine, Variant } from "../lib/lookup"

type Props = {
  label: string
  manufacturer: string
  lines: ModelLine[]
  loading?: boolean
  line: string
  variant: string
  description?: string
  disabled?: boolean
  onSelect: (line: ModelLine, variant: Variant) => void
}

const LEVEL_HINT: Record<number, string> = { 1: "Sport version", 2: "Performance version", 3: "Halo / track special" }

function chipClass(tier: number, active: boolean) {
  if (active) return "border-ink bg-ink font-semibold text-ground"
  if (tier >= 2) return "border-accent/50 bg-ground text-ink hover:bg-accent/10"
  if (tier === 1) return "border-ink3 bg-ground text-ink hover:bg-panel2"
  return "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
}

export default function ModelPicker({
  label,
  manufacturer,
  lines,
  loading = false,
  line,
  variant,
  description,
  disabled = false,
  onSelect,
}: Props) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState("")
  const searchRef = useRef<HTMLInputElement>(null)

  // most-listed lines first; brands without market data fall back to the first lines
  const popular = useMemo(() => {
    const withData = lines.filter((l) => l.has_data).sort((a, b) => b.listings - a.listings)
    return (withData.length ? withData : lines).slice(0, 8)
  }, [lines])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return lines
    return lines
      .map((l) => {
        if (l.line.toLowerCase().includes(q)) return l
        const vs = l.variants.filter((v) => v.name.toLowerCase().includes(q))
        return vs.length ? { ...l, variants: vs } : null
      })
      .filter((l): l is ModelLine => l !== null)
  }, [lines, query])

  function pick(l: ModelLine, v: Variant) {
    onSelect(l, v)
    setOpen(false)
    setQuery("")
  }

  const shown = variant && variant !== line ? variant : line

  return (
    <section className="overflow-hidden border border-line bg-panel">
      <div className="px-6 py-6 md:px-8">
        <p className="eyebrow">{label}</p>
        {description ? <p className="mt-2 text-sm leading-7 text-ink3">{description}</p> : null}

        <button
          type="button"
          disabled={disabled}
          onClick={() => {
            if (disabled) return
            setOpen((current) => !current)
            setTimeout(() => searchRef.current?.focus(), 50)
          }}
          className="mt-5 flex w-full items-center justify-between border border-line bg-ground px-5 py-4 text-left outline-none transition focus-visible:border-accent disabled:cursor-not-allowed disabled:opacity-45"
        >
          <span className={shown ? "font-display text-lg font-semibold text-ink" : "text-ink3"}>
            {shown || (manufacturer ? (loading ? "Loading models…" : "Select model") : "Select manufacturer first")}
            {shown && variant && variant !== line ? (
              <span className="ml-3 text-sm font-normal text-ink3">{line}</span>
            ) : null}
          </span>
          <span className="microlabel">{open ? "Close" : "Browse"}</span>
        </button>
      </div>

      <div className={`grid transition-[grid-template-rows] duration-300 ease-out ${open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
        <div className="overflow-hidden">
          <div className="border-t border-line px-6 py-6 md:px-8">
            <label htmlFor="model-search" className="microlabel">Search</label>
            <input
              id="model-search"
              ref={searchRef}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={`e.g. ${popular[0]?.line ?? "model"}, RS, AMG, GTI…`}
              className="field mt-2"
              autoComplete="off"
            />

            {!query ? (
              <>
                <p className="microlabel mt-6">Popular {manufacturer} models</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {popular.map((l) => (
                    <button
                      key={l.line}
                      type="button"
                      onClick={() => pick(l, l.variants[0])}
                      className={`border px-4 py-2 text-sm transition ${chipClass(0, l.line === line)}`}
                    >
                      {l.line}
                    </button>
                  ))}
                </div>
              </>
            ) : null}

            <p className="microlabel mt-8">{query ? `${filtered.length} matching models` : "All models"}</p>
            <div className="mt-3 max-h-[420px] overflow-y-auto border-t border-line">
              {filtered.map((l) => (
                <div
                  key={l.line}
                  className="grid gap-3 border-b border-line py-3 md:grid-cols-[minmax(150px,200px)_minmax(0,1fr)] md:items-start"
                >
                  <div className="min-w-0 pt-1.5">
                    <span className="font-display text-base font-semibold text-ink">{l.line}</span>
                    {!l.has_data ? <span className="ml-2 text-xs text-ink3">no market data</span> : null}
                  </div>
                  <div className="flex min-w-0 flex-wrap gap-2">
                    {l.variants.map((v) => (
                      <button
                        key={v.name}
                        type="button"
                        title={LEVEL_HINT[v.tier]}
                        onClick={() => pick(l, v)}
                        className={`border px-3 py-1.5 text-sm transition ${chipClass(v.tier, l.line === line && v.name === variant)}`}
                      >
                        {v.name}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
              {filtered.length === 0 ? (
                <p className="py-6 text-sm text-ink3">No model matches “{query}”.</p>
              ) : null}
            </div>
            <p className="mt-4 text-xs leading-6 text-ink3">
              Orange-edged versions are performance models (RS, M, AMG 63, GT3…). Trim packages
              like S line or M Sport aren&apos;t separate versions.
            </p>
          </div>
        </div>
      </div>
    </section>
  )
}
