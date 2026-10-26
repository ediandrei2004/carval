import Link from "next/link"
import ThemeToggle from "./ThemeToggle"

// Shared header: wordmark, the few places you can go, and the light / dark switch.
export default function Topbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-ground/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 md:px-6">
        <Link href="/" className="font-display text-[24px] font-bold tracking-tight">
          Car<span className="text-accent">Val</span>
        </Link>

        <nav className="flex items-center gap-1 text-[15px] md:gap-2">
          <Link href="/#explore" className="hidden rounded-md px-3 py-2 text-ink2 transition hover:text-ink sm:block">
            Explore
          </Link>
          <Link href="/showroom" className="hidden rounded-md px-3 py-2 text-ink2 transition hover:text-ink sm:block">
            Showroom
          </Link>
          <Link href="/valuation" className="btn-primary !px-4 !py-2 !text-[14.5px]">
            Value a car
          </Link>
          <span className="ml-1">
            <ThemeToggle />
          </span>
        </nav>
      </div>
    </header>
  )
}
