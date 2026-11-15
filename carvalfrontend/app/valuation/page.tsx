"use client"

import { useRouter, useSearchParams } from "next/navigation"
import { Suspense, useCallback, useState } from "react"
import CarForm from "../../components/CarForm"
import Topbar from "../../components/Topbar"
import { predictCar, PredictionRequest } from "../../lib/api"

type FormData = {
  manufacturer: string
  model: string
  variant: string
  variant_tier: string
  generation: string
  year: string
  mileage: string
  engine: string
  transmission: string
  drivetrain: string
  fuel_type: string
  exterior_color: string
  interior_color: string
}

// the fixed lists a link may fill in; brand, model, version, year and engine are checked against the
// brand's own lists once they load (CarForm)
const GEARBOXES = ["Automatic", "Manual", "Semi-automatic"]
const DRIVES = ["4WD", "Front Wheel Drive", "Rear Wheel Drive"]
const FUELS = ["Gasoline", "Diesel", "Electric/Gasoline", "Electric", "Electric/Diesel", "LPG", "CNG", "Ethanol"]

/** Links start the form pre-filled: /valuation?make=Skoda&model=Octavia (header search, brand tiles), or a
 * whole car (home page cards): &variant=RS6&tier=2&gen=C8&year=2021&km=45000&engine=…&gearbox=…&drive=…&fuel=… */
function fromLink(params: URLSearchParams): FormData {
  const get = (name: string) => params.get(name) ?? ""
  const oneOf = (name: string, allowed: string[]) => (allowed.includes(get(name)) ? get(name) : "")
  const digits = (name: string, max: number) => (/^\d+$/.test(get(name)) ? get(name).slice(0, max) : "")
  return {
    manufacturer: get("make"),
    model: get("model"),
    variant: get("variant"),
    variant_tier: digits("tier", 1),
    generation: get("gen"),
    year: digits("year", 4),
    mileage: digits("km", 6),
    engine: get("engine"),
    transmission: oneOf("gearbox", GEARBOXES),
    drivetrain: oneOf("drive", DRIVES),
    fuel_type: oneOf("fuel", FUELS),
    exterior_color: "",
    interior_color: "",
  }
}

export default function ValuationPage() {
  // useSearchParams needs a Suspense boundary so the page can still be prerendered
  return (
    <Suspense>
      <FromLink />
    </Suspense>
  )
}

function FromLink() {
  const params = useSearchParams()
  // picking another car in the header search while the form is open starts the form again with that car
  return <Valuation key={params.toString()} params={params} />
}

function Valuation({ params }: { params: URLSearchParams }) {
  const router = useRouter()

  const [formData, setFormData] = useState<FormData>(() => fromLink(params))

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  const handleCustomChange = useCallback((name: string, value: string) => {
    setFormData((prev) => {
      if (name === "manufacturer") {
        return {
          ...prev,
          manufacturer: value,
          model: "",
          variant: "",
          variant_tier: "",
          generation: "",
          year: "",
          engine: "",
          transmission: "",
          drivetrain: "",
          exterior_color: "",
          interior_color: "",
        }
      }

      if (name === "model") {
        return {
          ...prev,
          model: value,
          variant: "",
          variant_tier: "",
          generation: "",
          year: "",
          engine: "",
          transmission: "",
          drivetrain: "",
          exterior_color: "",
          interior_color: "",
        }
      }

      if (name === "year" && value !== prev.year) {
        // engine options depend on the year (a 2012 RS 5 is a V8, a 2019 one a V6)
        // and a new year may have one generation, or a different pair to choose from
        return { ...prev, year: value, engine: "", generation: "" }
      }

      if (name === "variant" && value !== prev.variant) {
        // years, engines, gearboxes and drivetrains differ per version
        return {
          ...prev,
          variant: value,
          generation: "",
          year: "",
          engine: "",
          transmission: "",
          drivetrain: "",
        }
      }

      return {
        ...prev,
        [name]: value,
      }
    })
  }, [])

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setLoading(true)
    setError("")

    try {
      const payload: PredictionRequest = {
        ...formData,
        year: Number(formData.year),
        mileage: Number(formData.mileage),
        variant_tier: formData.variant_tier === "" ? undefined : Number(formData.variant_tier),
        generation: formData.generation || undefined,
      }

      const prediction = await predictCar(payload)

      sessionStorage.setItem(
        "carval:last-valuation",
        JSON.stringify({
          formData: payload,
          result: prediction,
        })
      )

      router.push("/valuation/result")
    } catch {
      setError("We couldn't work out a price just now. Please try again in a moment.")
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      <div className="mx-auto max-w-[1360px] px-4 pb-20 pt-8 md:px-8">
        <h1 className="font-display text-3xl font-bold tracking-tight md:text-5xl">What&apos;s your car worth?</h1>
        <p className="mb-6 mt-2 text-ink2">Four quick questions. It&apos;s free, and you don&apos;t need an account.</p>

        <CarForm
          formData={formData}
          onCustomChange={handleCustomChange}
          onSubmit={handleSubmit}
          loading={loading}
          error={error}
        />
      </div>
    </main>
  )
}
