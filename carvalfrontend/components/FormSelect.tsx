type Props = {
  label: string
  name: string
  value: string
  options: string[]
  placeholder?: string
  onChange: (name: string, value: string) => void
  disabled?: boolean
}

export default function FormSelect({
  label,
  name,
  value,
  options,
  placeholder = "Select an option",
  onChange,
  disabled = false,
}: Props) {
  return (
    <div>
      {label ? <label className="microlabel mb-2 block">{label}</label> : null}

      <select
        name={name}
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(name, e.target.value)}
        className="field"
      >
        <option value="">{placeholder}</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </div>
  )
}
