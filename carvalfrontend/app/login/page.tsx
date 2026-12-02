import type { Metadata } from "next"
import { Suspense } from "react"
import AuthForm from "../../components/AuthForm"
import Topbar from "../../components/Topbar"

export const metadata: Metadata = { title: "Log in · CarVal" }

export default function LoginPage() {
  return (
    <main>
      <Topbar />
      {/* the form reads ?next= from the address, which Next.js wants inside a Suspense boundary */}
      <Suspense>
        <AuthForm mode="login" />
      </Suspense>
    </main>
  )
}
