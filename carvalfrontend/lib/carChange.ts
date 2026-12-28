// What changing one answer in the car form clears, shared by the valuation page and the sell form: a later answer
// that depended on the earlier one is no longer valid (a new brand has other models, a 2012 RS 5 is a V8 and a 2019
// one a V6, so a new year clears the engine).

type Car = {
  manufacturer: string
  model: string
  variant: string
  variant_tier: string
  generation: string
  year: string
  engine: string
  transmission: string
  drivetrain: string
  exterior_color: string
  interior_color: string
  shape: string
}

export function applyCarChange<T extends Car>(prev: T, name: string, value: string): T {
  if (name === "manufacturer") {
    return { ...prev, manufacturer: value, model: "", variant: "", variant_tier: "", generation: "", year: "", engine: "",
      transmission: "", drivetrain: "", exterior_color: "", interior_color: "", shape: "" }
  }
  if (name === "model") {
    return { ...prev, model: value, variant: "", variant_tier: "", generation: "", year: "", engine: "", transmission: "",
      drivetrain: "", exterior_color: "", interior_color: "", shape: "" }
  }
  if (name === "year" && value !== prev.year) {
    // engine options depend on the year, and a new year may have one generation or a different pair to choose from
    return { ...prev, year: value, engine: "", generation: "", shape: "" }
  }
  if (name === "variant" && value !== prev.variant) {
    // years, engines, gearboxes and drivetrains differ per version
    return { ...prev, variant: value, generation: "", year: "", engine: "", transmission: "", drivetrain: "" }
  }
  return { ...prev, [name]: value }
}
