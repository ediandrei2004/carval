"use client"

const DIGITS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]

type Props = {
  value: number
  className?: string
}

/**
 * Rolling-digit price display. Each digit is a column of 0–9 shifted with a
 * CSS transform, so changes roll like a mechanical odometer. Re-keyed by
 * string length so adding/removing a digit remounts cleanly.
 */
export default function Odometer({ value, className = "" }: Props) {
  const str = Math.max(0, Math.round(value)).toLocaleString("en-US")

  return (
    <span className={`odometer ${className}`} aria-live="polite" aria-label={`EUR ${str}`}>
      <span key={str.length} className="flex items-baseline" aria-hidden="true">
        {str.split("").map((ch, i) =>
          ch >= "0" && ch <= "9" ? (
            <span key={i} className="dcol">
              <span
                className="dstack"
                style={{ transform: `translateY(-${ch}em)` }}
              >
                {DIGITS.map((d) => (
                  <span key={d}>{d}</span>
                ))}
              </span>
            </span>
          ) : (
            <span key={i}>{ch}</span>
          )
        )}
      </span>
    </span>
  )
}
