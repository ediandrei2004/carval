// Accounts: talks to the API's /auth routes. The login itself lives in an httpOnly cookie the API sets, so this
// code never sees or stores a token; every request just says credentials: "include" so the browser sends it.
// That only works when the site and the API use the same host name (localhost:3000 and localhost:8000, see .env.local).

export type User = {
  id: number
  email: string
  display_name: string
  created_at: string
}

export const API_URL = process.env.NEXT_PUBLIC_API_URL

/** fetch against the API with the login cookie, turning error answers into readable messages */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { ...init, credentials: "include" })
  if (res.status === 204) return undefined as T
  const body = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, readableError(res.status, body))
  return body as T
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

type ValidationIssue = { loc?: (string | number)[]; msg?: string; type?: string }

// The API answers {"detail": "message"} for its own checks and a list of issues for invalid input; the list is
// written for developers, so the common cases get plain sentences here.
function readableError(status: number, body: { detail?: string | ValidationIssue[] } | null): string {
  const detail = body?.detail
  if (typeof detail === "string") return detail
  if (Array.isArray(detail) && detail.length) {
    const issue = detail[0]
    const field = String(issue.loc?.[issue.loc.length - 1] ?? "")
    if (field === "email") return "That doesn't look like an email address."
    if (field === "password" && issue.type === "string_too_short") return "Your password needs at least 10 characters."
    if (field === "display_name") return "Your name needs at least 2 characters."
    return issue.msg ?? "Something in the form isn't right."
  }
  if (status >= 500) return "Something went wrong on our side. Please try again."
  return "That didn't work. Please try again."
}

const json = (data: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
})

export const account = {
  me: () => api<User>("/auth/me"),
  login: (email: string, password: string) => api<User>("/auth/login", json({ email, password })),
  register: (email: string, password: string, display_name: string) =>
    api<User>("/auth/register", json({ email, password, display_name })),
  logout: () => api<void>("/auth/logout", { method: "POST" }),
}
