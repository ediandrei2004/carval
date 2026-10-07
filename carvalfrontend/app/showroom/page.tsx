import Link from "next/link"
import Topbar from "../../components/Topbar"

export default function ShowroomPage() {
  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      <section className="px-5 lg:px-12">
        <div className="hud border border-t-0 border-line bg-panel">
          <span className="hud-tick tl" />
          <span className="hud-tick br" />

          <div className="flex min-h-[70vh] flex-col items-start justify-center px-6 py-16 md:px-14 lg:px-20">
            <p className="eyebrow">Under construction</p>

            <h1 className="font-display mt-6 max-w-[14ch] text-[clamp(44px,6.5vw,96px)] font-bold leading-[0.95]">
              THE SHOWROOM IS BEING <span className="text-accent">BUILT.</span>
            </h1>

            <p className="mt-7 max-w-[54ch] text-lg leading-8 text-ink2">
              All 107,951 European listings, browsable like inventory — every car
              stamped with the model&apos;s fair-price verdict. Overpriced flagged,
              deals surfaced, and rotating cuts like{" "}
              <em className="not-italic text-ink">depreciation disasters</em> and{" "}
              <em className="not-italic text-ink">best €/hp under €20k</em>.
            </p>

            <div className="mt-10">
              <Link href="/valuation" className="btn-primary">
                Value your car meanwhile
              </Link>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}
