import Link from "next/link"
import AccountMenu from "./AccountMenu"
import SiteSearch from "./SiteSearch"
import ThemeToggle from "./ThemeToggle"

// Shared header: wordmark, the search, the few places you can go, and the light / dark switch.
export default function Topbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-ground/90 backdrop-blur">
      <div className="page flex items-center gap-2 py-3 sm:gap-5">
        <Link href="/" className="font-display shrink-0 text-[24px] font-bold tracking-tight">
          Car<span className="text-accent">Val</span>
        </Link>

        <SiteSearch />

        <nav className="flex shrink-0 items-center gap-2 text-[15px] sm:ml-auto">
          <Link href="/cars" className="hidden px-3 py-2 text-ink2 transition hover:text-ink md:block">
            Cars for sale
          </Link>
          <Link href="/valuation" className="btn-primary !px-4 !py-2 !text-[14.5px]">
            Value a car
          </Link>
          <AccountMenu />
          <ThemeToggle />
        </nav>
      </div>
    </header>
  )
}
