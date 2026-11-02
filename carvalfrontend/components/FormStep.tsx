// One numbered question on the valuation form; the number turns into a tick once it's answered.

export function chip(active: boolean) {
  return `rounded-md border px-3.5 py-2 text-sm transition ${
    active ? "border-accent bg-accent/15 font-semibold text-accent" : "border-line bg-ground text-ink2 hover:border-ink3 hover:text-ink"
  }`
}

type Props = {
  n: number
  title: string
  hint?: string
  done?: boolean
  optional?: boolean
  children: React.ReactNode
}

export default function FormStep({ n, title, hint, done = false, optional = false, children }: Props) {
  return (
    <section className="rounded-xl border border-line bg-panel p-5 md:p-6">
      <div className="flex items-start gap-3">
        <span
          aria-hidden="true"
          className={`grid h-8 w-8 shrink-0 place-items-center rounded-full text-sm font-bold ${
            done ? "bg-accent text-[var(--on-accent)]" : "bg-panel2 text-ink2"
          }`}
        >
          {done ? "✓" : n}
        </span>
        <div className="min-w-0">
          <h2 className="font-display text-xl font-bold leading-8 md:text-2xl">
            {title}
            {optional ? <span className="ml-2 font-sans text-sm font-normal text-ink3">optional</span> : null}
          </h2>
          {hint ? <p className="mt-0.5 text-sm leading-6 text-ink3">{hint}</p> : null}
        </div>
      </div>
      <div className="mt-4">{children}</div>
    </section>
  )
}
