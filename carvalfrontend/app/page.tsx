import Link from "next/link"
import Topbar from "../components/Topbar"

export default function HomePage() {
  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      {/* ============ HERO ============ */}
      <section className="px-5 lg:px-12">
        <div className="hud border border-t-0 border-line bg-panel">
          <span className="hud-tick tl" />
          <span className="hud-tick br" />

          <div className="flex min-h-[62vh] flex-col justify-center px-6 py-16 md:px-14 lg:px-20">
            <p className="eyebrow">European market intelligence</p>

            <h1 className="font-display mt-7 max-w-[16ch] text-[clamp(52px,8vw,128px)] font-bold leading-[0.95]">
              KNOW WHAT YOUR CAR IS{" "}
              <span className="text-accent">ACTUALLY WORTH.</span>
            </h1>

            <p className="mt-8 max-w-[52ch] text-lg leading-8 text-ink2">
              One model, trained on <strong className="text-ink">107,951 real European
              listings</strong>. No account, no guesswork — a price, a market range,
              and a live curve you can drag until you believe it.
            </p>

            <div className="mt-10 flex flex-wrap items-center gap-4">
              <Link href="/valuation" className="btn-primary">
                Value your car
              </Link>
              <a href="#how" className="btn-ghost">
                How it works
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* ============ STAT STRIP ============ */}
      <section className="px-5 lg:px-12">
        <div className="grid border border-t-0 border-line bg-panel md:grid-cols-3">
          <div className="border-b border-line px-8 py-7 md:border-b-0 md:border-r">
            <p className="font-display text-4xl font-bold tabular-nums">107,951</p>
            <p className="mt-1 text-sm text-ink3">European listings behind every estimate</p>
          </div>
          <div className="border-b border-line px-8 py-7 md:border-b-0 md:border-r">
            <p className="font-display text-4xl font-bold tabular-nums">95%</p>
            <p className="mt-1 text-sm text-ink3">of market price variation explained (R²&nbsp;0.95)</p>
          </div>
          <div className="px-8 py-7">
            <p className="font-display text-4xl font-bold tabular-nums">&lt;50 ms</p>
            <p className="mt-1 text-sm text-ink3">per prediction — fast enough to drag a slider</p>
          </div>
        </div>
      </section>

      {/* ============ HOW IT WORKS ============ */}
      <section id="how" className="px-5 py-20 lg:px-12">
        <p className="eyebrow">How it works</p>
        <h2 className="font-display mt-5 text-[clamp(32px,4vw,56px)] font-bold leading-tight">
          Three steps. No account.
        </h2>

        <div className="mt-10 grid border border-line bg-panel lg:grid-cols-3">
          <div className="border-b border-line p-8 lg:border-b-0 lg:border-r lg:p-10">
            <p className="font-display text-3xl font-bold text-accent">01</p>
            <h3 className="font-display mt-4 text-2xl font-bold">Describe the car</h3>
            <p className="mt-3 leading-7 text-ink2">
              Make, model, year, mileage. Engine and spec details sharpen the estimate
              but nothing is mandatory beyond the basics.
            </p>
          </div>
          <div className="border-b border-line p-8 lg:border-b-0 lg:border-r lg:p-10">
            <p className="font-display text-3xl font-bold text-accent">02</p>
            <h3 className="font-display mt-4 text-2xl font-bold">Get the number</h3>
            <p className="mt-3 leading-7 text-ink2">
              The model prices your exact configuration against comparable listings —
              same family, same generation, same spec.
            </p>
          </div>
          <div className="p-8 lg:p-10">
            <p className="font-display text-3xl font-bold text-accent">03</p>
            <h3 className="font-display mt-4 text-2xl font-bold">Interrogate it</h3>
            <p className="mt-3 leading-7 text-ink2">
              Drag the mileage slider, step the year, watch the price respond live.
              What would it be worth at 200,000 km? Move the odometer and see.
            </p>
          </div>
        </div>
      </section>

      {/* ============ SHOWROOM TEASER ============ */}
      <section className="px-5 pb-20 lg:px-12">
        <div className="hud border border-line bg-panel">
          <span className="hud-tick tr" />
          <span className="hud-tick bl" />
          <div className="flex flex-wrap items-center justify-between gap-6 px-8 py-10 md:px-14">
            <div>
              <p className="eyebrow">Coming next</p>
              <h2 className="font-display mt-4 text-[clamp(28px,3vw,44px)] font-bold">
                The Showroom
              </h2>
              <p className="mt-3 max-w-[52ch] leading-7 text-ink2">
                Browse all 107,951 cars with the model&apos;s verdict on every one —
                which listings were priced over market, and which were the deals.
              </p>
            </div>
            <Link href="/showroom" className="btn-ghost">
              Preview
            </Link>
          </div>
        </div>
      </section>

      {/* ============ FOOTER ============ */}
      <footer className="border-t border-line">
        <div className="flex flex-wrap items-center justify-between gap-4 px-5 py-8 text-sm text-ink3 lg:px-12">
          <span>
            <span className="font-display font-bold text-ink">
              CAR<span className="text-accent">VAL</span>
            </span>{" "}
            — European market valuation, grounded in real listings.
          </span>
          <div className="flex gap-6">
            <Link href="/valuation" className="transition hover:text-ink">
              Value your car
            </Link>
            <Link href="/showroom" className="transition hover:text-ink">
              Showroom
            </Link>
          </div>
        </div>
      </footer>
    </main>
  )
}
