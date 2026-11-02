// A titled block of a long page (listing page, valuation result).
export default function Section({ title, kicker, children }: { title: string; kicker?: string; children: React.ReactNode }) {
  return (
    <section className="border-t border-line pt-8">
      <h2 className="font-display text-2xl font-bold tracking-tight md:text-3xl">{title}</h2>
      {kicker ? <p className="mt-1 text-ink2">{kicker}</p> : null}
      <div className="mt-6">{children}</div>
    </section>
  )
}
