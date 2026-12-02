import type { Metadata } from "next"
import Link from "next/link"
import MyListings from "../../components/MyListings"
import RequireLogin from "../../components/RequireLogin"
import Topbar from "../../components/Topbar"

export const metadata: Metadata = { title: "My listings · CarVal" }

export default function MyListingsPage() {
  return (
    <main className="min-h-screen pb-20">
      <Topbar />
      <div className="page pt-8">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <h1 className="t-display">My listings</h1>
          <Link href="/sell" className="btn-primary">Sell a car</Link>
        </div>
        <RequireLogin>
          <MyListings />
        </RequireLogin>
      </div>
    </main>
  )
}
