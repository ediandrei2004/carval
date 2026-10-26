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
      setError("Could not reach the model. Is the backend running?")
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen text-ink">
      <Topbar />

      <section className="px-5 lg:px-12">
        <div className="hud border border-t-0 border-line bg-panel">
          <span className="hud-tick tl" />
          <span className="hud-tick br" />

          <div className="px-6 py-12 md:px-14 lg:px-20">
            <p className="eyebrow">Vehicle intake</p>
            <h1 className="font-display mt-5 max-w-[18ch] text-[clamp(36px,5vw,72px)] font-bold leading-[0.98]">
              TELL US ABOUT <span className="text-accent">THE CAR.</span>
            </h1>
            <p className="mt-5 max-w-[52ch] leading-8 text-ink2">
              Make, model, version, year, mileage — that&apos;s enough for a number. Everything
              in the spec section makes it sharper.
            </p>
          </div>
        </div>
      </section>

      <section className="px-5 py-10 lg:px-12">
        <div className="mx-auto max-w-3xl">
          <CarForm
            formData={formData}
            onCustomChange={handleCustomChange}
            onSubmit={handleSubmit}
            loading={loading}
          />

          {error ? (
            <div className="mt-6 border border-accent/40 bg-accent/10 p-4 text-center text-sm text-ink">
              {error}
            </div>
          ) : null}
        </div>
      </section>
    </main>
  )
}
