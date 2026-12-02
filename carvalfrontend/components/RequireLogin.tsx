"use client"

import { usePathname, useRouter } from "next/navigation"
import { useEffect } from "react"
import { useAuth } from "./AuthProvider"

// Pages that need an account: visitors are sent to the login page and brought back here afterwards. (The API checks
// the login on every request anyway; this only spares visitors a form they can't send.)
export default function RequireLogin({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  const router = useRouter()
  const pathname = usePathname()

  useEffect(() => {
    if (!loading && !user) router.replace(`/login?next=${encodeURIComponent(pathname)}`)
  }, [loading, user, router, pathname])

  if (loading || !user) return <div className="page py-16"><p className="t-body">One moment…</p></div>
  return <>{children}</>
}
