"use client"

import { useEffect, useMemo, useState } from "react"
import FormSelect from "./FormSelect"
import ManufacturerPicker from "./ManufacturerPicker"
import MileagePicker from "./MileagePicker"
import ModelPicker from "./ModelPicker"
import { enginesForYear, generationsForYear, loadLines, loadMakes, MakeIndexEntry, ModelLine } from "../lib/lookup"

type FormData = {
  manufacturer: string
  model: string
  variant: string
  variant_tier: string
  generation: string
  year: string
  mileage: string
  engine: string
  transmission: string
  drivetrain: string
  fuel_type: string
  exterior_color: string
  interior_color: string
}

type Props = {
  formData: FormData
  onCustomChange: (name: string, value: string) => void
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void
  loading: boolean
}

const FUELS = ["Gasoline", "Diesel", "Electric/Gasoline", "Electric", "Electric/Diesel", "LPG"]

export default function CarForm({
  formData,
  onCustomChange,
  onSubmit,
  loading,
}: Props) {
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [makes, setMakes] = useState<MakeIndexEntry[]>([])
  const [lines, setLines] = useState<ModelLine[]>([])
  const [linesFor, setLinesFor] = useState("")

  useEffect(() => {
    loadMakes().then(setMakes).catch(() => setMakes([]))
  }, [])

  const selectedMake = useMemo(
    () => makes.find((m) => m.name === formData.manufacturer) ?? null,
    [makes, formData.manufacturer]
  )

  useEffect(() => {
    if (!selectedMake) return
    let live = true
    loadLines(selectedMake.slug)
      .then((l) => {
        if (live) {
          setLines(l)
          setLinesFor(selectedMake.name)
        }
      })
      .catch(() => live && setLines([]))
    return () => {
      live = false
    }
  }, [selectedMake])

  const currentLines = useMemo(
    () => (linesFor === formData.manufacturer ? lines : []),
    [lines, linesFor, formData.manufacturer]
  )
  const linesLoading = Boolean(selectedMake) && linesFor !== formData.manufacturer

  const selectedLine = useMemo(
    () => currentLines.find((l) => l.line === formData.model) ?? null,
    [currentLines, formData.model]
  )
  const selectedVariant = useMemo(
    () => selectedLine?.variants.find((v) => v.name === formData.variant) ?? null,
    [selectedLine, formData.variant]
  )

  // a model link (/valuation?make=Skoda&model=Octavia) sets the line but no version: start with its
  // standard version, so the year can be picked right away (the version chips can still change it)
  useEffect(() => {
    if (!selectedLine || formData.variant) return
    const base =
      selectedLine.variants.find((v) => v.name === selectedLine.line) ??
      selectedLine.variants.find((v) => v.tier === 0) ??
      selectedLine.variants[0]
    if (base) {
      onCustomChange("variant", base.name)
      onCustomChange("variant_tier", String(base.tier))
    }
  }, [selectedLine, formData.variant, onCustomChange])

  const years = useMemo(() => (selectedVariant ? selectedVariant.years.map(String) : []), [selectedVariant])
  // engines that actually existed in the chosen year (a 2012 RS 5 is a 4.2 V8, a 2019 one a 2.9 V6)
  // ... and, in a changeover year, to the chosen generation (a 2016 A5 F5 has none of the 8T's engines)
  const engines = useMemo(
    () => enginesForYear(selectedVariant, formData.year, formData.generation),
    [selectedVariant, formData.year, formData.generation]
  )
  const engineLabels = useMemo(
    () => engines.map((e) => (formData.year ? e.label : `${e.label} (${e.from}–${e.to})`)),
    [engines, formData.year]
  )

  const engineValue = engineLabels[engines.findIndex((e) => e.label === formData.engine)] ?? ""

  // a changeover year (2010 Passat: B6 until autumn, B7 after) — the year alone can't tell them apart
  const yearGenerations = useMemo(() => generationsForYear(selectedLine, formData.year), [selectedLine, formData.year])
  const newestGeneration = yearGenerations.length
    ? yearGenerations.reduce((a, b) => (b.from > a.from ? b : a)).code
    : ""

  const yearOutsideData =
    selectedVariant && formData.year && !selectedVariant.data_years.includes(Number(formData.year))

  return (
    <section>
      <form onSubmit={onSubmit} className="space-y-5">
        <ManufacturerPicker
          label="Manufacturer"
          name="manufacturer"
          value={formData.manufacturer}
          options={makes.map((m) => m.name)}
          placeholder={makes.length ? "Select manufacturer" : "Loading brands…"}
          description="Pick the brand first — it opens the rest of the flow."
          onChange={onCustomChange}
        />

        {selectedMake && !selectedMake.has_data ? (
          <p className="border border-line bg-panel px-6 py-4 text-sm leading-7 text-ink3">
            We have no {selectedMake.name} listings in our market data yet. The estimate will come from
            similar cars (class, brand level, engine, age) and is a rough guide only.
          </p>
        ) : null}

        <ModelPicker
          label="Model"
          manufacturer={formData.manufacturer}
          lines={currentLines}
          loading={linesLoading}
          line={formData.model}
          variant={formData.variant}
          description="Pick the model or straight away its sport version — A5 · S5 · RS 5."
          disabled={!formData.manufacturer || linesLoading}
          onSelect={(l, v) => {
            onCustomChange("model", l.line)
            onCustomChange("variant", v.name)
            onCustomChange("variant_tier", String(v.tier))
          }}
        />

        <div className="grid gap-5 xl:grid-cols-[minmax(240px,0.4fr)_minmax(320px,0.6fr)]">
          <section className="border border-line bg-panel px-6 py-6 md:px-8">
            <p className="eyebrow">First registration</p>
            <p className="mt-2 text-sm leading-7 text-ink3">
              Year the car first hit the road.
            </p>

            <div className="mt-5">
              <FormSelect
                label=""
                name="year"
                value={formData.year}
                options={years}
                placeholder={formData.variant ? "Select year" : "Select model first"}
                onChange={onCustomChange}
                disabled={!formData.variant}
              />
            </div>

            {yearGenerations.length > 1 ? (
              <div className="mt-5">
                <p className="microlabel">Which generation?</p>
                <p className="mt-2 text-xs leading-6 text-ink3">
                  {formData.year} was a changeover year for the {formData.model}.
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {yearGenerations.map((g) => {
                    const active = formData.generation === g.code
                    return (
                      <button
                        key={g.code}
                        type="button"
                        aria-pressed={active}
                        onClick={() => {
                          const next = active ? "" : g.code
                          onCustomChange("generation", next)
                          // an engine picked earlier may not exist in the newly chosen generation
                          const keep = enginesForYear(selectedVariant, formData.year, next)
                          if (formData.engine && !keep.some((e) => e.label === formData.engine)) {
                            onCustomChange("engine", "")
                          }
                        }}
                        className={`border px-3 py-1.5 text-sm transition ${
                          active
                            ? "border-ink bg-ink font-semibold text-ground"
                            : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
                        }`}
                      >
                        {g.code}
                        <span className={`ml-2 text-xs ${active ? "text-ground/70" : "text-ink3"}`}>
                          {g.from}–{g.to ?? "today"}
                        </span>
                      </button>
                    )
                  })}
                </div>
                {!formData.generation ? (
                  <p className="mt-2 text-xs leading-6 text-ink3">
                    Not sure? Leave it and we&apos;ll assume the newer {newestGeneration}.
                  </p>
                ) : null}
              </div>
            ) : null}

            {yearOutsideData ? (
              <p className="mt-3 text-xs leading-6 text-ink3">
                Our data has no listings of this version from {formData.year}, so this estimate
                leans on similar cars and is less certain.
              </p>
            ) : null}
          </section>

          <MileagePicker
            value={formData.mileage}
            onChange={(value) => onCustomChange("mileage", value)}
          />
        </div>

        <section className="border border-line bg-panel p-6 md:p-8">
          <button
            type="button"
            onClick={() => setShowAdvanced((prev) => !prev)}
            className="flex w-full items-center justify-between gap-4 text-left"
          >
            <div>
              <p className="eyebrow">Spec details</p>
              <p className="mt-2 text-sm leading-7 text-ink3">
                Engine, transmission, drivetrain, colors — each one sharpens the estimate.
              </p>
            </div>

            <span className="microlabel border border-line bg-ground px-4 py-2">
              {showAdvanced ? "Close" : "Open"}
            </span>
          </button>

          <div
            className={`grid transition-[grid-template-rows] duration-300 ease-out ${
              showAdvanced ? "mt-6 grid-rows-[1fr]" : "mt-0 grid-rows-[0fr]"
            }`}
          >
            <div className="overflow-hidden">
              <div className="grid gap-4 md:grid-cols-2">
                <FormSelect
                  label={formData.year ? `Engine (${formData.year})` : "Engine"}
                  name="engine"
                  value={engineValue}
                  options={engineLabels}
                  placeholder={
                    !formData.variant ? "Select model first" : engines.length ? "Select engine" : "No engine data for this year"
                  }
                  onChange={(name, label) => {
                    // the label may carry a year range suffix when no year is picked yet
                    const engine = engines[engineLabels.indexOf(label)]
                    onCustomChange(name, engine ? engine.label : "")
                    if (engine?.fuel) onCustomChange("fuel_type", engine.fuel)
                    // in a changeover year, an engine only one of the generations had settles the question
                    const owners = (engine?.gens ?? []).filter((c) => yearGenerations.some((g) => g.code === c))
                    if (!formData.generation && yearGenerations.length > 1 && owners.length === 1) {
                      onCustomChange("generation", owners[0])
                    }
                  }}
                  disabled={!formData.variant || engines.length === 0}
                />

                <FormSelect
                  label="Fuel type"
                  name="fuel_type"
                  value={formData.fuel_type}
                  options={FUELS}
                  placeholder="Select fuel type"
                  onChange={onCustomChange}
                  disabled={false}
                />

                <FormSelect
                  label="Transmission"
                  name="transmission"
                  value={formData.transmission}
                  options={selectedVariant?.transmissions ?? []}
                  placeholder={formData.variant ? "Select transmission" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.variant}
                />

                <FormSelect
                  label="Drivetrain"
                  name="drivetrain"
                  value={formData.drivetrain}
                  options={selectedVariant?.drivetrains ?? []}
                  placeholder={formData.variant ? "Select drivetrain" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.variant}
                />

                <FormSelect
                  label="Exterior color"
                  name="exterior_color"
                  value={formData.exterior_color}
                  options={selectedLine?.exterior_colors ?? []}
                  placeholder={formData.model ? "Select exterior color" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.model}
                />

                <FormSelect
                  label="Interior color"
                  name="interior_color"
                  value={formData.interior_color}
                  options={selectedLine?.interior_colors ?? []}
                  placeholder={formData.model ? "Select interior color" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.model}
                />
              </div>
            </div>
          </div>
        </section>

        <button
          type="submit"
          disabled={loading || !formData.manufacturer || !formData.model || !formData.variant || !formData.year || !formData.mileage}
          className="btn-primary w-full"
        >
          {loading ? "Running the model…" : "Get the number"}
        </button>
      </form>
    </section>
  )
}
