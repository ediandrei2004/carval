import Link from "next/link"

type Props = {
  telemetry?: boolean
}

export default function Topbar({ telemetry = true }: Props) {
  return (
    <>
      <div className="redline" />
      <header className="border-b border-line bg-ground">
        <div className="flex w-full items-center justify-between gap-6 px-5 py-4 lg:px-12">
          <Link
            href="/"
            className="font-display inline-block -skew-x-6 text-[26px] font-bold tracking-wide"
          >
            CAR<span className="text-accent">VAL</span>
          </Link>

          {telemetry ? (
            <div className="microlabel hidden items-center gap-8 md:flex">
              <span className="flex items-center gap-2 text-ink2">
                <i className="live-dot" />
                Live
              </span>
              <span className="h-3.5 w-px bg-line" />
              <span>
                Model <b className="font-semibold text-ink2">EU_V1 · XGBoost</b>
              </span>
              <span className="h-3.5 w-px bg-line" />
              <span>
                Trained on <b className="font-semibold text-ink2">107,951 listings</b>
              </span>
            </div>
          ) : null}

          <nav className="flex items-center gap-6">
            <Link href="/showroom" className="microlabel transition hover:text-ink">
              Showroom
            </Link>
            <Link
              href="/valuation"
              className="btn-primary !px-5 !py-2.5 !text-[13px]"
            >
              Value your car
            </Link>
          </nav>
        </div>
      </header>
    </>
  )
}
