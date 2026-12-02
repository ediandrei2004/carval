import ListingView from "../../../components/ListingView"
import Topbar from "../../../components/Topbar"

// A listing from the database. Loaded in the browser (ListingView), so the owner's login cookie decides whether a
// draft can be seen and whether the edit controls appear.
export default async function CarListingPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return (
    <main className="min-h-screen">
      <Topbar />
      <ListingView id={id} />
    </main>
  )
}
