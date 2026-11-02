"use client"

import { useState } from "react"
import FormStep, { chip } from "./FormStep"

type Props = {
  n: number
  value: string
  onChange: (value: string) => void
}

const MILEAGE_PRESETS = [25000, 50000, 100000, 150000, 200000]

export default function MileagePicker({ n, value, onChange }: Props) {
  // plain digits while typing, commas after: adding commas per keystroke would throw the cursor to the end
  const [typing, setTyping] = useState(false)

  return (
    <FormStep n={n} title="How many kilometres?" hint="As shown on the odometer. A rough number is fine." done={Boolean(value)}>
      <div className="relative">
        <input
          id="mileage"
          name="mileage"
          type="text"
          aria-label="Kilometres"
          value={typing || !value ? value : Number(value).toLocaleString("en-US")}
          onFocus={() => setTyping(true)}
          onBlur={() => setTyping(false)}
          onChange={(e) => onChange(e.target.value.replace(/\D/g, "").slice(0, 6))}
          placeholder="e.g. 145,000"
          inputMode="numeric"
          autoComplete="off"
          className="field pr-12 tabular-nums"
          required
        />
        <span className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-sm text-ink3">km</span>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {MILEAGE_PRESETS.map((preset) => (
          <button
            key={preset}
            type="button"
            aria-pressed={value === String(preset)}
            onClick={() => onChange(String(preset))}
            className={`${chip(value === String(preset))} tabular-nums`}
          >
            {preset / 1000}k
          </button>
        ))}
      </div>
    </FormStep>
  )
}
