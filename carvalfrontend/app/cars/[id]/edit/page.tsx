import type { Metadata } from "next"
import EditListing from "../../../../components/EditListing"
import RequireLogin from "../../../../components/RequireLogin"
import Topbar from "../../../../components/Topbar"

export const metadata: Metadata = { title: "Edit listing · CarVal" }

export default async function EditListingPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return (
    <main className="min-h-screen pb-20">
      <Topbar />
      <div className="page pt-8">
        <RequireLogin>
          <EditListing id={id} />
        </RequireLogin>
      </div>
    </main>
  )
}
