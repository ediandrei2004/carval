"use client"

import { useEffect, useMemo, useState } from "react"
import FormSelect from "./FormSelect"
import ManufacturerPicker from "./ManufacturerPicker"
import MileagePicker from "./MileagePicker"
import ModelPicker from "./ModelPicker"
import VariantPicker, { VariantOption } from "./VariantPicker"
import lookup from "../lib/valuation_lookup_ui.json"

// make → model line → variants (built by CARValML/scripts/build_eu_ui_lookup.py)
type VariantEntry = VariantOption & {
  years: number[]
  data_years: number[]
  engines: string[]
  transmissions: string[]
  drivetrains: string[]
}

type LineEntry = {
  segment: string
  exterior_colors: string[]
  interior_colors: string[]
  variants: VariantEntry[]
}

type LookupType = Record<string, Record<string, LineEntry>>

const typedLookup = lookup as LookupType

type FormData = {
  manufacturer: string
  model: string
  variant: string
  variant_tier: string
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

export default function CarForm({
  formData,
  onCustomChange,
  onSubmit,
  loading,
}: Props) {
  const [showAdvanced, setShowAdvanced] = useState(false)

  const manufacturers = useMemo(
    () => Object.keys(typedLookup).sort((a, b) => a.localeCompare(b)),
    []
  )

  const models = useMemo(() => {
    if (!formData.manufacturer || !typedLookup[formData.manufacturer]) return []
    return Object.keys(typedLookup[formData.manufacturer]).sort((a, b) => a.localeCompare(b))
  }, [formData.manufacturer])

  const selectedLine = useMemo(() => {
    if (!formData.manufacturer || !formData.model) return null
    return typedLookup[formData.manufacturer]?.[formData.model] ?? null
  }, [formData.manufacturer, formData.model])

  const variants = useMemo(() => selectedLine?.variants ?? [], [selectedLine])

  const selectedVariant = useMemo(
    () => variants.find((v) => v.name === formData.variant) ?? null,
    [variants, formData.variant]
  )

  // a new model line starts on its standard version, so a quick valuation never stalls here
  useEffect(() => {
    if (formData.model && !formData.variant && variants.length > 0) {
      onCustomChange("variant", variants[0].name)
      onCustomChange("variant_tier", String(variants[0].tier))
    }
  }, [formData.model, formData.variant, variants, onCustomChange])

  const years = useMemo(
    () => (selectedVariant ? selectedVariant.years.map(String) : []),
    [selectedVariant]
  )

  const engines = selectedVariant?.engines ?? []
  const transmissions = selectedVariant?.transmissions ?? []
  const drivetrains = selectedVariant?.drivetrains ?? []
  const exteriorColors = selectedLine?.exterior_colors ?? []
  const interiorColors = selectedLine?.interior_colors ?? []

  const yearOutsideData =
    selectedVariant && formData.year && !selectedVariant.data_years.includes(Number(formData.year))

  return (
    <section>
      <form onSubmit={onSubmit} className="space-y-5">
        <ManufacturerPicker
          label="Manufacturer"
          name="manufacturer"
          value={formData.manufacturer}
          options={manufacturers}
          placeholder="Select manufacturer"
          description="Pick the brand first — it opens the rest of the flow."
          onChange={onCustomChange}
        />

        <ModelPicker
          label="Model"
          name="model"
          manufacturer={formData.manufacturer}
          value={formData.model}
          options={models}
          placeholder={formData.manufacturer ? "Select model" : "Select manufacturer first"}
          description="The model line — sport and performance versions come next."
          onChange={onCustomChange}
          disabled={!formData.manufacturer}
        />

        <VariantPicker
          modelLine={formData.model}
          value={formData.variant}
          options={variants}
          disabled={!formData.model}
          onSelect={(v) => {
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
                  label="Engine"
                  name="engine"
                  value={formData.engine}
                  options={engines}
                  placeholder={formData.variant ? "Select engine" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.variant}
                />

                <FormSelect
                  label="Fuel type"
                  name="fuel_type"
                  value={formData.fuel_type}
                  options={["Gasoline", "Diesel", "Electric/Gasoline", "Electric", "Electric/Diesel", "LPG"]}
                  placeholder="Select fuel type"
                  onChange={onCustomChange}
                  disabled={false}
                />

                <FormSelect
                  label="Transmission"
                  name="transmission"
                  value={formData.transmission}
                  options={transmissions}
                  placeholder={formData.variant ? "Select transmission" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.variant}
                />

                <FormSelect
                  label="Drivetrain"
                  name="drivetrain"
                  value={formData.drivetrain}
                  options={drivetrains}
                  placeholder={formData.variant ? "Select drivetrain" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.variant}
                />

                <FormSelect
                  label="Exterior color"
                  name="exterior_color"
                  value={formData.exterior_color}
                  options={exteriorColors}
                  placeholder={formData.model ? "Select exterior color" : "Select model first"}
                  onChange={onCustomChange}
                  disabled={!formData.model}
                />

                <FormSelect
                  label="Interior color"
                  name="interior_color"
                  value={formData.interior_color}
                  options={interiorColors}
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
