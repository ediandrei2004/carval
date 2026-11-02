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

export default function ValuationPage() {
  // useSearchParams needs a Suspense boundary so the page can still be prerendered
  return (
    <Suspense>
      <Valuation />
    </Suspense>
  )
}

function Valuation() {
  const router = useRouter()
  // links like /valuation?make=Skoda&model=Octavia (home page brand chips, model cards) start pre-filled
  const params = useSearchParams()

  const [formData, setFormData] = useState<FormData>(() => ({
    manufacturer: params.get("make") ?? "",
    model: params.get("model") ?? "",
    variant: "",
    variant_tier: "",
    generation: "",
    year: "",
    mileage: "",
    engine: "",
    transmission: "",
    drivetrain: "",
    fuel_type: "",
    exterior_color: "",
    interior_color: "",
  }))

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
