import type { Metadata } from "next"
import { Suspense } from "react"
import AuthForm from "../../components/AuthForm"
import Topbar from "../../components/Topbar"

export const metadata: Metadata = { title: "Create an account · CarVal" }

export default function RegisterPage() {
  return (
    <main>
      <Topbar />
      <Suspense>
        <AuthForm mode="register" />
      </Suspense>
    </main>
  )
}
