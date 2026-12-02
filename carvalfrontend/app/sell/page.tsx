import type { Metadata } from "next"
import ListingForm from "../../components/ListingForm"
import RequireLogin from "../../components/RequireLogin"
import Topbar from "../../components/Topbar"

export const metadata: Metadata = { title: "Sell your car · CarVal" }

export default function SellPage() {
  return (
    <main className="min-h-screen pb-20">
      <Topbar />
      <div className="page pt-8">
        <h1 className="t-display">Sell your car</h1>
        <p className="t-body mb-8 mt-2">First the car, so our model can price it. Then your listing: price, description and photos.</p>
        <RequireLogin>
          <ListingForm />
        </RequireLogin>
      </div>
    </main>
  )
}
