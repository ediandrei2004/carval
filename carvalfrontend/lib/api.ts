import { API_URL } from "./account"

export type PredictionRequest = {
  manufacturer: string
  model: string
  variant?: string
  variant_tier?: number
  generation?: string // chosen in a changeover year ("B6"); empty = newer one assumed
  year: number
  mileage: number
  engine?: string
  transmission?: string
  drivetrain?: string
  fuel_type?: string
  exterior_color?: string
  interior_color?: string
  shape?: string // "sportback": only asked for models sold in several shapes
  asking_price?: number // deal check
}

export type Support = {
  comparable_listings: number // listings of the same model/version within ±2 model years
  level: string // 200+ · 50-199 · 10-49 · 1-9 · 0 · unseen line · unseen brand
  note: string
}

export type Deal = {
  verdict: "suspiciously low" | "good deal" | "fair" | "overpriced" | "far above market"
  difference_pct: number
  note: string
}

export type Driver = {
  factor: string // Model, Version, Generation, Age, Mileage, Engine, Gearbox …
  detail: string // what it is for this car ("80,000 km", "RS 5")
  effect_eur: number // SHAP share of (price − baseline); all drivers add up exactly
  effect_pct: number
}

export type PredictionResponse = {
  predicted_price: number // median of the market for this car
  baseline_price: number // the model's price for the average listing
  drivers: Driver[] // SHAP explanation, largest effect first
  price_range_low: number // calibrated 80% band: 8 in 10 comparable cars are listed inside it
  price_range_high: number
  typical_low: number // calibrated 50% band: the middle half of the market
  typical_high: number
  support: Support
  explanations: string[]
  deal: Deal | null
  market_year?: number | null // prices are this year's market
}

export type CurvePoint = {
  mileage: number
  price: number
  low?: number // 80% band at this mileage
  high?: number
}

export type CurveResponse = {
  points: CurvePoint[]
}

export type IdentifyResponse = {
  found_car: boolean
  sure: boolean
  candidates: { make: string; model: string; confidence: number }[] // three different model lines, best first
}


export async function identifyPhoto(photo: File, signal?: AbortSignal): Promise<IdentifyResponse> {
  const body = new FormData()
  body.append("photo", photo)
  const response = await fetch(`${API_URL}/identify`, { method: "POST", body, signal })

  if (!response.ok) {
    throw new Error("Identify failed")
  }

  return response.json()
}

export async function predictCar(
  data: PredictionRequest,
  signal?: AbortSignal
): Promise<PredictionResponse> {
  const response = await fetch(`${API_URL}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
    signal,
  })

  if (!response.ok) {
    throw new Error("Prediction failed")
  }

  return response.json()
}

export async function predictCurve(
  car: PredictionRequest,
  mileages: number[],
  signal?: AbortSignal
): Promise<CurveResponse> {
  const response = await fetch(`${API_URL}/predict/curve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ car, mileages }),
    signal,
  })

  if (!response.ok) {
    throw new Error("Curve prediction failed")
  }

  return response.json()
}
