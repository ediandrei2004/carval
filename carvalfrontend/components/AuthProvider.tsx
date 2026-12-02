"use client"

import { createContext, useCallback, useContext, useEffect, useState } from "react"
import { account, User } from "../lib/account"

type Auth = {
  user: User | null
  loading: boolean // true until the first "who am I" answer, so pages don't flash "log in" for a logged-in user
  setUser: (user: User | null) => void
  logout: () => Promise<void>
}

const AuthContext = createContext<Auth>({ user: null, loading: true, setUser: () => {}, logout: async () => {} })

// Asks the API once per page load who is logged in (the cookie decides) and shares the answer with every page.
export default function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    account
      .me()
      .then((u) => alive && setUser(u))
      .catch(() => alive && setUser(null)) // 401 = a visitor; a network error also just means "not logged in"
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [])

  const logout = useCallback(async () => {
    await account.logout().catch(() => {})
    setUser(null)
  }, [])

  return <AuthContext.Provider value={{ user, loading, setUser, logout }}>{children}</AuthContext.Provider>
}

export function useAuth(): Auth {
  return useContext(AuthContext)
}
