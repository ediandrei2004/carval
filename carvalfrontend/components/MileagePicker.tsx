"use client"

type Props = {
  value: string
  onChange: (value: string) => void
}

const MILEAGE_PRESETS = [25000, 50000, 100000, 150000, 200000]

export default function MileagePicker({ value, onChange }: Props) {
  return (
    <section className="border border-line bg-panel px-6 py-6 md:px-8">
      <p className="eyebrow">Mileage</p>
      <p className="mt-2 text-sm leading-7 text-ink3">
        Exact kilometres, or snap to a common odometer point.
      </p>

      <input
        name="mileage"
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value.replace(/\D/g, ""))}
        placeholder="145000"
        inputMode="numeric"
        pattern="[0-9]*"
        className="field mt-5 font-display text-lg font-semibold tabular-nums"
        required
      />

      <div className="mt-4 flex flex-wrap gap-2">
        {MILEAGE_PRESETS.map((preset) => {
          const active = value === String(preset)

          return (
            <button
              key={preset}
              type="button"
              onClick={() => onChange(String(preset))}
              className={`border px-3.5 py-2 text-sm tabular-nums transition ${
                active
                  ? "border-ink bg-ink font-semibold text-ground"
                  : "border-line bg-ground text-ink2 hover:bg-panel2 hover:text-ink"
              }`}
            >
              {preset.toLocaleString()} km
            </button>
          )
        })}
      </div>
    </section>
  )
}
