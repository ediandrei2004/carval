export type PredictionRequest = {
  manufacturer: string
  model: string
  variant?: string
  variant_tier?: number
  year: number
  mileage: number
  engine?: string
  transmission?: string
  drivetrain?: string
  fuel_type?: string
  exterior_color?: string
  interior_color?: string
}

export type PredictionResponse = {
  predicted_price: number
  price_range_low: number
  price_range_high: number
  confidence: number
  explanations: string[]
}

export type CurvePoint = {
  mileage: number
  price: number
}

export type CurveResponse = {
  points: CurvePoint[]
}

const API_URL = process.env.NEXT_PUBLIC_API_URL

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
