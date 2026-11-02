"use client"

import { useMemo, useState } from "react"
import Collapse from "./Collapse"
import FormStep, { chip } from "./FormStep"
import type { ModelLine, Variant } from "../lib/lookup"

type Props = {
  n: number
  manufacturer: string
  lines: ModelLine[]
  loading?: boolean
  line: string
  variant: string
  onSelect: (line: ModelLine, variant: Variant) => void
}

const LEVEL_HINT: Record<number, string> = { 1: "Sport version", 2: "Performance version", 3: "Halo / track special" }

function versionChip(tier: number, active: boolean) {
  if (active || tier === 0) return chip(active)
  return `${chip(false)} ${tier >= 2 ? "!border-accent/60 !text-ink" : "!border-ink3 !text-ink"}`
}

// Each model is a row with its versions as chips (A5 · S5 · RS 5), so one click picks both.
// CarForm remounts this per brand: it opens by itself until a model is picked.
export default function ModelPicker({ n, manufacturer, lines, loading = false, line, variant, onSelect }: Props) {
  const [open, setOpen] = useState(!line)
  const [query, setQuery] = useState("")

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
    <FormStep n={n} title="Which model?" hint={manufacturer && open ? "Pick the model, or go straight to its sport version." : undefined} done={Boolean(variant)}>
      {!manufacturer ? <p className="text-sm text-ink3">Choose a brand first.</p> : null}
      {manufacturer && loading ? <p className="text-sm text-ink3">Loading models…</p> : null}

      <Collapse open={Boolean(manufacturer && !loading && shown)}>
        <div className="flex items-center justify-between gap-3">
          <span className="text-lg font-semibold">{shown}</span>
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

      <Collapse open={Boolean(manufacturer && !loading && open)}>
        <div className={shown ? "mt-4 border-t border-line pt-4" : ""}>
          <input
            aria-label="Search models"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={`Search, e.g. ${popular[0]?.line ?? "model"}, RS, AMG, GTI…`}
            className="field"
            autoComplete="off"
          />

          {!query ? (
            <>
              <p className="mt-5 text-sm font-medium text-ink2">Popular {manufacturer} models</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {popular.map((l) => (
                  <button key={l.line} type="button" onClick={() => pick(l, l.variants[0])} className={chip(l.line === line)}>
                    {l.line}
                  </button>
                ))}
              </div>
            </>
          ) : null}

          <p className="mt-5 text-sm font-medium text-ink2">{query ? `${filtered.length} matching models` : "All models and versions"}</p>
          <div className="mt-2 max-h-[420px] overflow-y-auto border-t border-line pr-1">
            {filtered.map((l) => (
              <div key={l.line} className="grid gap-2 border-b border-line py-3 md:grid-cols-[minmax(130px,170px)_minmax(0,1fr)] md:items-start">
                <div className="min-w-0 md:pt-2">
                  <span className="font-semibold">{l.line}</span>
                  {!l.has_data ? <span className="ml-2 text-xs text-ink3">no market data</span> : null}
                </div>
                <div className="flex min-w-0 flex-wrap gap-2">
                  {l.variants.map((v) => (
                    <button
                      key={v.name}
                      type="button"
                      title={LEVEL_HINT[v.tier]}
                      aria-pressed={l.line === line && v.name === variant}
                      onClick={() => pick(l, v)}
                      className={versionChip(v.tier, l.line === line && v.name === variant)}
                    >
                      {v.name}
                    </button>
                  ))}
                </div>
              </div>
            ))}
            {filtered.length === 0 ? <p className="py-6 text-sm text-ink3">No model matches “{query}”.</p> : null}
          </div>
          <p className="mt-3 text-xs leading-5 text-ink3">
            Green-edged versions are performance models (RS, M, AMG 63, GT3…). Trim packages like S line or M Sport
            aren&apos;t separate versions.
          </p>
        </div>
      </Collapse>
    </FormStep>
  )
}
