"use client"

import Link from "next/link"
import { useRouter, useSearchParams } from "next/navigation"
import { useState } from "react"
import { account } from "../lib/account"
import { useAuth } from "./AuthProvider"

type Props = { mode: "login" | "register" }

/** Only paths on this site, so a crafted ?next= can't send someone to another website after logging in. */
function safeNext(next: string | null): string {
  // read it the way the browser will: "/\evil.com" and "//evil.com" both mean another site
  if (!next || !next.startsWith("/")) return "/"
  try {
    const url = new URL(next, "http://carval.invalid")
    const ours = url.origin === "http://carval.invalid" && !url.pathname.startsWith("//")
    return ours ? url.pathname + url.search + url.hash : "/"
  } catch {
    return "/"
  }
}

// The login and sign-up forms: same layout, one extra field for sign-up.
export default function AuthForm({ mode }: Props) {
  const register = mode === "register"
  const { setUser } = useAuth()
  const router = useRouter()
  const params = useSearchParams()
  const next = safeNext(params.get("next"))
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setError("")
    setBusy(true)
    try {
      const user = register ? await account.register(email, password, name) : await account.login(email, password)
      setUser(user)
      router.push(next)
    } catch (err) {
      setError(err instanceof Error ? err.message : "That didn't work. Please try again.")
      setBusy(false)
    }
  }

  const other = register ? "/login" : "/register"
  const otherHref = next !== "/" ? `${other}?next=${encodeURIComponent(next)}` : other

  return (
    <div className="page py-12 md:py-16">
      <div className="max-w-[400px]">
        <h1 className="t-display">{register ? "Create an account" : "Log in"}</h1>
        <p className="t-body mt-2">
          {register ? "You need an account to list a car for sale. Valuing a car stays free without one." : "Welcome back."}
        </p>

        <form onSubmit={submit} className="mt-8 space-y-5" noValidate>
          {register ? (
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium">Your name</span>
              <input className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name"
                required minLength={2} maxLength={80} />
              <span className="t-meta mt-1 block">Shown on your listings.</span>
            </label>
          ) : null}
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium">Email</span>
            <input className="field" type="email" value={email} onChange={(e) => setEmail(e.target.value)}
              autoComplete="email" required />
          </label>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium">Password</span>
            <input className="field" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
              autoComplete={register ? "new-password" : "current-password"} required minLength={register ? 10 : 1} maxLength={128} />
            {register ? <span className="t-meta mt-1 block">At least 10 characters. A short sentence works well.</span> : null}
          </label>

          {error ? (
            <p role="alert" className="text-sm text-[var(--bad)]">
              {error}
            </p>
          ) : null}

          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? "One moment…" : register ? "Create account" : "Log in"}
          </button>
        </form>

        <p className="t-meta mt-6">
          {register ? "Already have an account? " : "New here? "}
          <Link href={otherHref} className="link">
            {register ? "Log in" : "Create an account"}
          </Link>
        </p>
      </div>
    </div>
  )
}
