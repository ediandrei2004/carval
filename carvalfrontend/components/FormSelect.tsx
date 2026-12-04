type Props = {
  label: string
  name: string
  value: string
  options: string[]
  labels?: Record<string, string> // what to show for a value ("Gasoline" → "Petrol"); the value itself is what the model expects
  placeholder?: string
  onChange: (name: string, value: string) => void
  disabled?: boolean
  group?: { label: string; options: string[] } // more options under a heading, after the main ones
}

export default function FormSelect({
  label,
  name,
  value,
  options,
  labels,
  placeholder = "Select an option",
  onChange,
  disabled = false,
  group,
}: Props) {
  return (
    <div>
      {label ? (
        <label htmlFor={name} className="mb-1.5 block text-sm font-medium text-ink2">
          {label}
        </label>
      ) : null}

      <select
        id={name}
        name={name}
        value={value}
        disabled={disabled}
        aria-label={label ? undefined : name}
        onChange={(e) => onChange(name, e.target.value)}
        className="field"
      >
        <option value="">{placeholder}</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {labels?.[option] ?? option}
          </option>
        ))}
        {group?.options.length ? (
          <optgroup label={group.label}>
            {group.options.map((option) => (
              <option key={option} value={option}>
                {labels?.[option] ?? option}
              </option>
            ))}
          </optgroup>
        ) : null}
      </select>
    </div>
  )
}
