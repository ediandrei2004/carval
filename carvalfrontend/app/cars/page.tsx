import type { Metadata } from "next"
import BrowseListings from "../../components/BrowseListings"
import Topbar from "../../components/Topbar"

export const metadata: Metadata = { title: "Cars for sale · CarVal" }

export default function CarsPage() {
  return (
    <main className="min-h-screen pb-20">
      <Topbar />
      <div className="page pt-8">
        <h1 className="t-display">Cars for sale</h1>
        <p className="t-body mt-2">Every listing is checked by our price model: you see the asking price and what we think it&apos;s worth.</p>
        <BrowseListings />
      </div>
    </main>
  )
}
