"use client"

import { useEffect, useMemo, useState } from "react"
import { num } from "../lib/format"
import { engineYearsText, enginesForYear, generationsForYear, loadLines, loadMakes, MakeIndexEntry, ModelLine, SHAPE, shapesFor, typedPower } from "../lib/lookup"
import CarSilhouette, { kindForSegment } from "./CarSilhouette"
import Collapse from "./Collapse"
import FormSelect from "./FormSelect"
import FormStep, { chip } from "./FormStep"
import { DRIVE, FUEL } from "./ListingParts"
import ManufacturerPicker from "./ManufacturerPicker"
import MileagePicker from "./MileagePicker"
import ModelPicker from "./ModelPicker"
import PhotoIdentify from "./PhotoIdentify"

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
  shape: string
}

type Props = {
  formData: FormData
  onCustomChange: (name: string, value: string) => void
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void
  loading: boolean
  error?: string
  submitLabel?: string // "Get my price" on the valuation page, "Continue" when selling a car
}

// must match the price model's fuel_type values exactly; CNG and Ethanol come from the catalog's natural-gas and
// flex-fuel engines (the Passat 1.4 TSI EcoFuel, the A4 2.0 TFSI flexible fuel)
const FUELS = ["Gasoline", "Diesel", "Electric/Gasoline", "Electric", "Electric/Diesel", "LPG", "CNG", "Ethanol"]

export default function CarForm({ formData, onCustomChange, onSubmit, loading, error, submitLabel = "Get my price" }: Props) {
  const [showMore, setShowMore] = useState(false)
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
  const linesLoading = Boolean(formData.manufacturer) && linesFor !== formData.manufacturer

  const selectedLine = useMemo(
    () => currentLines.find((l) => l.line === formData.model) ?? null,
    [currentLines, formData.model]
  )
  const selectedVariant = useMemo(
    () => selectedLine?.variants.find((v) => v.name === formData.variant) ?? null,
    [selectedLine, formData.variant]
  )

  // a model link (/valuation?make=Skoda&model=Octavia) sets the line but no version: start with its
  // standard version, so the year can be picked right away (the version chips can still change it).
  // A link may also name a version: one this model doesn't have falls back to the standard version too,
  // and one named without its level (the header search) gets the level from the list.
  useEffect(() => {
    if (!selectedLine) return
    if (selectedVariant) {
      if (formData.variant_tier === "") onCustomChange("variant_tier", String(selectedVariant.tier))
      return
    }
    const base =
      selectedLine.variants.find((v) => v.name === selectedLine.line) ??
      selectedLine.variants.find((v) => v.tier === 0) ??
      selectedLine.variants[0]
    if (base) {
      onCustomChange("variant", base.name)
      onCustomChange("variant_tier", String(base.tier))
    }
  }, [selectedLine, selectedVariant, formData.variant_tier, onCustomChange])

  // newest first: most cars being valued are fairly recent
  const years = useMemo(
    () => (selectedVariant ? [...selectedVariant.years].sort((a, b) => b - a).map(String) : []),
    [selectedVariant]
  )
  // a changeover year (2010 Passat: B6 until autumn, B7 after) — the year alone can't tell them apart
  const yearGenerations = useMemo(() => generationsForYear(selectedLine, formData.year), [selectedLine, formData.year])
  const newestGeneration = yearGenerations.length
    ? yearGenerations.reduce((a, b) => (b.from > a.from ? b : a)).code
    : ""
  // engines that actually existed in the chosen year (a 2012 RS 5 is a 4.2 V8, a 2019 one a 2.9 V6)
  // ... and in its generation: the chosen one in a changeover year (a 2016 A5 F5 has none of the 8T's
  // engines), or the only one built that year (a 2017 A5 is an F5, whatever the 8T engine's dates say)
  const engineGeneration = formData.generation || (yearGenerations.length === 1 ? yearGenerations[0].code : "")
  const engines = useMemo(
    () => enginesForYear(selectedVariant, formData.year, engineGeneration),
    [selectedVariant, formData.year, engineGeneration]
  )
  // a link can carry a year, generation or engine this version never had (the form itself only offers
  // real ones): drop it, so the price is never worked out for a car that didn't exist
  useEffect(() => {
    if (!selectedVariant) return
    if (formData.year && !selectedVariant.years.includes(Number(formData.year))) onCustomChange("year", "")
    else if (formData.generation && !yearGenerations.some((g) => g.code === formData.generation)) onCustomChange("generation", "")
    else if (formData.engine && !typedPower(formData.engine) && !engines.some((e) => e.label === formData.engine)) onCustomChange("engine", "")
  }, [selectedVariant, formData.year, formData.generation, formData.engine, yearGenerations, engines, onCustomChange])

  // engines seldom sold in the EU (the A5's 1.4 petrol) wait behind "Other engine", so the list stays short;
  // they show straight away when one of them is already picked, or when there's nothing else
  const engineKey = `${formData.variant}|${formData.year}|${engineGeneration}`
  const [rareShownFor, setRareShownFor] = useState("")
  const commonEngines = engines.filter((e) => !e.rare)
  const rareEngines = engines.filter((e) => e.rare)
  const showRare =
    rareShownFor === engineKey || commonEngines.length === 0 || rareEngines.some((e) => e.label === formData.engine)
  const shownEngines = showRare ? [...commonEngines, ...rareEngines] : commonEngines
  const engineLabels = shownEngines.map((e) => (formData.year ? e.label : `${e.label} (${engineYearsText(e)})`))
  const commonLabels = engineLabels.slice(0, commonEngines.length)
  const rareLabels = engineLabels.slice(commonEngines.length)
  const MORE_ENGINES = "__more__"
  // not every engine is in the catalog: the owner can type the power instead
  const TYPE_POWER = "__type__"
  const engineOptions = [
    ...(commonLabels.length === 0 ? engineLabels : commonLabels),
    ...(commonLabels.length && !showRare && rareEngines.length ? [MORE_ENGINES] : []),
    TYPE_POWER,
  ]
  const typed = typedPower(formData.engine)
  const [powerFor, setPowerFor] = useState("")
  const [powerText, setPowerText] = useState("")
  const typingPower = Boolean(typed) || powerFor === engineKey

  const engineValue = typingPower
    ? TYPE_POWER
    : engineLabels[shownEngines.findIndex((e) => e.label === formData.engine)] ?? ""

  const yearOutsideData =
    selectedVariant && formData.year && !selectedVariant.data_years.includes(Number(formData.year))

  const shownModel = formData.variant && formData.variant !== formData.model ? formData.variant : formData.model
  const shapes = shapesFor(selectedLine, formData.year)
  const missing = [
    !formData.manufacturer && "brand",
    !formData.variant && "model",
    !formData.year && "year",
    !formData.mileage && "kilometres",
  ].filter(Boolean)
  const summary: [string, string][] = [
    ["Brand", formData.manufacturer],
    ["Model", shownModel],
    ["First registered", [formData.year, formData.generation].filter(Boolean).join(" · ")],
    ["Shape", shapes.includes(formData.shape) ? SHAPE[formData.shape] : ""],
    ["Kilometres", formData.mileage ? `${num(Number(formData.mileage))} km` : ""],
    ["Engine", formData.engine],
    ["Gearbox", formData.transmission],
  ]

  return (
    <form onSubmit={onSubmit} className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px] lg:items-start">
      <div className="min-w-0 space-y-4">
        <PhotoIdentify
          make={formData.manufacturer}
          model={formData.model}
          onPick={(make, model) => {
            onCustomChange("manufacturer", make)
            onCustomChange("model", model)
          }}
        />

        <ManufacturerPicker
          n={1}
          value={formData.manufacturer}
          options={makes.map((m) => m.name)}
          onChange={(value) => onCustomChange("manufacturer", value)}
        />

        {selectedMake && !selectedMake.has_data ? (
          <p className="rounded-xl border border-line bg-panel px-5 py-4 text-sm leading-6 text-ink2">
            We have no {selectedMake.name} listings in our market data yet. The estimate will come from similar cars
            (class, brand level, engine, age) and is a rough guide only.
          </p>
        ) : null}

        <ModelPicker
          key={formData.manufacturer}
          n={2}
          manufacturer={formData.manufacturer}
          lines={currentLines}
          loading={linesLoading}
          line={formData.model}
          variant={formData.variant}
          onSelect={(l, v) => {
            onCustomChange("model", l.line)
            onCustomChange("variant", v.name)
            onCustomChange("variant_tier", String(v.tier))
          }}
        />

        <div className="grid gap-4 xl:grid-cols-2">
          <FormStep n={3} title="What year?" hint="When the car was first registered." done={Boolean(formData.year)}>
            <FormSelect
              label=""
              name="year"
              value={formData.year}
              options={years}
              placeholder={formData.variant ? "Select year" : "Choose a model first"}
              onChange={onCustomChange}
              disabled={!formData.variant}
            />

            {yearGenerations.length > 1 ? (
              <div className="mt-4">
                <p className="text-sm font-medium text-ink2">Which generation?</p>
                <p className="mt-0.5 text-xs leading-5 text-ink3">
                  {formData.year} was a changeover year for the {formData.model}.
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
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
                        className={chip(active)}
                      >
                        {g.code}
                        <span className="ml-2 text-xs font-normal opacity-70">
                          {g.from}–{g.to ?? "today"}
                        </span>
                      </button>
                    )
                  })}
                </div>
                {!formData.generation ? (
                  <p className="mt-2 text-xs leading-5 text-ink3">
                    Not sure? Leave it and we&apos;ll assume the newer {newestGeneration}.
                  </p>
                ) : null}
              </div>
            ) : null}

            {shapes.length ? (
              <div className="mt-4">
                <p className="text-sm font-medium text-ink2">Which shape is it?</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {shapes.map((s) => {
                    const active = formData.shape === s
                    return (
                      <button
                        key={s}
                        type="button"
                        aria-pressed={active}
                        onClick={() => onCustomChange("shape", active ? "" : s)}
                        className={chip(active)}
                      >
                        {SHAPE[s]}
                      </button>
                    )
                  })}
                </div>
              </div>
            ) : null}

            {yearOutsideData ? (
              <p className="mt-3 text-xs leading-5 text-ink3">
                Our data has no listings of this version from {formData.year}, so this estimate leans on similar cars
                and is less certain.
              </p>
            ) : null}
          </FormStep>

          <MileagePicker n={4} value={formData.mileage} onChange={(value) => onCustomChange("mileage", value)} />
        </div>

        <FormStep
          n={5}
          title="Engine and gearbox"
          hint="Skip these if you're not sure. Filling them in makes the price more exact."
          done={Boolean(formData.engine && formData.transmission)}
          optional
        >
          <div className="grid gap-4 md:grid-cols-2">
            <div>
            <FormSelect
              label="Engine"
              name="engine"
              value={engineValue}
              options={engineOptions}
              labels={{
                [MORE_ENGINES]: `Other engine (${rareEngines.length} less common)…`,
                [TYPE_POWER]: "Not listed: I'll type the horsepower",
              }}
              group={showRare && commonLabels.length ? { label: "Less common engines", options: rareLabels } : undefined}
              placeholder={
                !formData.variant ? "Choose a model first" : engines.length ? "Select engine" : "Not in our list"
              }
              onChange={(name, label) => {
                if (label === MORE_ENGINES) {
                  setRareShownFor(engineKey)
                  // open the list again, now with the rare engines (browsers without showPicker just show it closed)
                  setTimeout(() => {
                    try {
                      ;(document.getElementById("engine") as HTMLSelectElement | null)?.showPicker?.()
                    } catch {}
                  }, 0)
                  return
                }
                if (label === TYPE_POWER) {
                  setPowerFor(engineKey)
                  setPowerText("")
                  onCustomChange(name, "")
                  setShowMore(true) // the list can't fill in the fuel this time
                  return
                }
                setPowerFor("")
                // the label may carry a year range suffix when no year is picked yet
                const engine = shownEngines[engineLabels.indexOf(label)]
                onCustomChange(name, engine ? engine.label : "")
                if (engine?.fuel) onCustomChange("fuel_type", engine.fuel)
                // in a changeover year, an engine only one of the generations had settles the question
                const owners = (engine?.gens ?? []).filter((c) => yearGenerations.some((g) => g.code === c))
                if (!formData.generation && yearGenerations.length > 1 && owners.length === 1) {
                  onCustomChange("generation", owners[0])
                }
              }}
              disabled={!formData.variant}
            />
            {typingPower ? (
              <div className="mt-3">
                <label htmlFor="engine-power" className="text-sm font-medium text-ink2">
                  Horsepower
                </label>
                <input
                  id="engine-power"
                  inputMode="numeric"
                  maxLength={4}
                  placeholder="e.g. 170"
                  value={powerText || typed}
                  onChange={(e) => {
                    const hp = e.target.value.replace(/\D/g, "")
                    setPowerText(hp)
                    setPowerFor(engineKey)
                    onCustomChange("engine", Number(hp) >= 30 && Number(hp) <= 1500 ? `${Number(hp)} HP` : "")
                  }}
                  className="field mt-1 w-full"
                />
                <p className="mt-1.5 text-xs leading-5 text-ink3">
                  {powerText && !typed ? "Enter a number from 30 to 1500." : "Pick the fuel below too, for a better price."}
                </p>
              </div>
            ) : null}
            </div>

            <FormSelect
              label="Gearbox"
              name="transmission"
              value={formData.transmission}
              options={selectedVariant?.transmissions ?? []}
              placeholder={formData.variant ? "Select gearbox" : "Choose a model first"}
              onChange={onCustomChange}
              disabled={!formData.variant}
            />
          </div>

          <button
            type="button"
            aria-expanded={showMore}
            onClick={() => setShowMore((prev) => !prev)}
            className="mt-4 text-sm font-medium text-accent underline-offset-4 hover:underline"
          >
            {showMore ? "Fewer details" : "More details: fuel, drive, colours"}
          </button>

          <Collapse open={showMore}>
            <div className="mt-4 grid gap-4 border-t border-line pt-4 md:grid-cols-2">
              <FormSelect
                label="Fuel"
                name="fuel_type"
                value={formData.fuel_type}
                options={FUELS}
                labels={FUEL}
                placeholder="Select fuel"
                onChange={onCustomChange}
              />

              <FormSelect
                label="Drive"
                name="drivetrain"
                value={formData.drivetrain}
                options={selectedVariant?.drivetrains ?? []}
                labels={DRIVE}
                placeholder={formData.variant ? "Select drive" : "Choose a model first"}
                onChange={onCustomChange}
                disabled={!formData.variant}
              />

              <FormSelect
                label="Colour"
                name="exterior_color"
                value={formData.exterior_color}
                options={selectedLine?.exterior_colors ?? []}
                placeholder={formData.model ? "Select colour" : "Choose a model first"}
                onChange={onCustomChange}
                disabled={!formData.model}
              />

              <FormSelect
                label="Interior colour"
                name="interior_color"
                value={formData.interior_color}
                options={selectedLine?.interior_colors ?? []}
                placeholder={formData.model ? "Select interior colour" : "Choose a model first"}
                onChange={onCustomChange}
                disabled={!formData.model}
              />
            </div>
          </Collapse>
        </FormStep>
      </div>

      {/* what's been answered so far, and the one button; stays in view on wide screens */}
      <aside className="rounded-2xl border border-line bg-panel p-5 lg:sticky lg:top-20">
        <h2 className="font-display text-xl font-bold">Your car</h2>
        <CarSilhouette
          kind={kindForSegment(selectedLine?.segment ?? "")}
          className={`mx-auto mt-2 w-44 ${selectedLine ? "text-ink2" : "text-line"}`}
        />
        <dl className="mt-3 divide-y divide-line border-t border-line text-sm">
          {summary
            .filter(([k, v]) => v || k === "Brand" || k === "Model" || k === "First registered" || k === "Kilometres")
            .map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 py-2">
                <dt className="shrink-0 text-ink3">{k}</dt>
                <dd className="min-w-0 text-right font-medium">{v || <span className="font-normal text-ink3">–</span>}</dd>
              </div>
            ))}
        </dl>

        <button type="submit" disabled={loading || missing.length > 0} className="btn-primary mt-4 w-full">
          {loading ? "Working it out…" : submitLabel}
        </button>
        {missing.length ? <p className="mt-2 text-center text-xs text-ink3">Still needed: {missing.join(", ")}</p> : null}
        {error ? (
          <p role="alert" className="mt-3 rounded-lg border border-line bg-panel2 px-3 py-2 text-sm text-ink">
            {error}
          </p>
        ) : null}
      </aside>
    </form>
  )
}
