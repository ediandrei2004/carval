"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { useEffect, useRef, useState } from "react"
import { useAuth } from "./AuthProvider"

// The header's account corner: "Log in" for visitors; for a logged-in seller, their name opening a small menu.
export default function AccountMenu() {
  const { user, loading, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const box = useRef<HTMLDivElement>(null)
  const pathname = usePathname()
  const router = useRouter()

  // close on a click elsewhere or Escape
  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => box.current && !box.current.contains(e.target as Node) && setOpen(false)
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false)
    document.addEventListener("mousedown", onDown)
    document.addEventListener("keydown", onKey)
    return () => {
      document.removeEventListener("mousedown", onDown)
      document.removeEventListener("keydown", onKey)
    }
  }, [open])

  // on phones the header has room for icons only (like the search button), so the words show from 640px up
  if (loading) return <span className="inline-block w-9 sm:w-[60px]" aria-hidden="true" />
  if (!user) {
    const next = pathname && pathname !== "/login" && pathname !== "/register" ? `?next=${encodeURIComponent(pathname)}` : ""
    return (
      <Link href={`/login${next}`} aria-label="Log in" className="icon-btn sm:!flex sm:!w-auto sm:!border-0 items-center sm:px-3 sm:py-2 text-ink2 transition hover:text-ink">
        <PersonIcon className="sm:hidden" />
        <span className="hidden sm:inline">Log in</span>
      </Link>
    )
  }

  const first = user.display_name.split(" ")[0]
  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Account: ${user.display_name}`}
        onClick={() => setOpen((o) => !o)}
        className="icon-btn sm:!flex sm:!w-auto sm:!border-0 max-w-[140px] items-center gap-1.5 sm:px-3 sm:py-2 text-ink2 transition hover:text-ink"
      >
        <PersonIcon className="sm:hidden" />
        <span className="hidden truncate sm:inline">{first}</span>
        <span aria-hidden="true" className="hidden text-[10px] sm:inline">▾</span>
      </button>
      {open ? (
        <div role="menu" className="absolute right-0 top-full z-50 mt-1 w-52 rounded-[var(--radius)] border border-line bg-panel py-1">
          <p className="t-meta truncate px-4 py-2">{user.email}</p>
          <Link role="menuitem" href="/sell" onClick={() => setOpen(false)} className="block px-4 py-2 hover:bg-panel-2">
            Sell your car
          </Link>
          <Link role="menuitem" href="/my-listings" onClick={() => setOpen(false)} className="block px-4 py-2 hover:bg-panel-2">
            My listings
          </Link>
          <button
            role="menuitem"
            type="button"
            onClick={async () => {
              setOpen(false)
              await logout()
              router.push("/")
            }}
            className="block w-full border-t border-line px-4 py-2 text-left text-ink2 hover:bg-panel-2 hover:text-ink"
          >
            Log out
          </button>
        </div>
      ) : null}
    </div>
  )
}

function PersonIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true" className={className}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7" strokeLinecap="round" />
    </svg>
  )
}
