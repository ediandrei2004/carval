from pydantic import BaseModel, Field
from typing import List, Optional


class CarInput(BaseModel):
    manufacturer: str = Field(..., example="Audi")
    model: str = Field(..., example="A5")              # model line (old form: model family)
    year: int = Field(..., ge=1980, le=2035, example=2015)
    mileage: int = Field(..., ge=0, example=145000)

    # performance variant from the form's variant step; both optional so the old
    # form keeps working (the taxonomy rules then infer it from `model`)
    variant: Optional[str] = Field(None, example="RS 5")
    variant_tier: Optional[int] = Field(None, ge=0, le=3, example=2)
    # generation chosen in the form when the year had two (2010 Passat: "B6" or "B7");
    # empty = the newer one is assumed
    generation: Optional[str] = Field(None, example="B6")

    engine: Optional[str] = Field(None, example="3.0L Diesel")
    transmission: Optional[str] = Field(None, example="Automatic")
    drivetrain: Optional[str] = Field(None, example="All-wheel Drive")
    fuel_type: Optional[str] = Field(None, example="Gasoline")
    exterior_color: Optional[str] = Field(None, example="Black")
    interior_color: Optional[str] = Field(None, example="Beige")
    # saloon · estate · coupe · sportback · cabrio · hatch · suv · van (read from eu_v10 on)
    shape: Optional[str] = Field(None, max_length=20, example="sportback")

    # deal check: the price a seller is asking for this car
    asking_price: Optional[float] = Field(None, gt=0, example=42500)


class Support(BaseModel):
    comparable_listings: int        # training listings, same model/version, model year within ±2
    level: str                      # 200+ · 50-199 · 10-49 · 1-9 · 0 · unseen line · unseen brand
    note: str


class Deal(BaseModel):
    verdict: str                    # suspiciously low · good deal · fair · overpriced · far above market
    difference_pct: float           # asking price vs the estimate
    note: str


class Driver(BaseModel):
    factor: str                     # Model, Version, Generation, Age, Mileage, Engine, Gearbox, …
    detail: str                     # what it is for this car ("80,000 km", "RS 5")
    effect_eur: float               # SHAP share of (price − baseline); all drivers add up exactly
    effect_pct: float               # the factor's multiplicative effect on its own


class PredictionResponse(BaseModel):
    predicted_price: float          # median of the market for this car
    baseline_price: float           # the model's price for the average listing
    drivers: List[Driver]           # SHAP explanation, largest effect first
    price_range_low: float          # calibrated 80% band: 8 in 10 comparable cars are listed inside it
    price_range_high: float
    typical_low: float              # calibrated 50% band: the middle half of the market
    typical_high: float
    support: Support
    explanations: List[str]
    deal: Optional[Deal] = None
    market_year: Optional[int] = None  # prices are this year's market (the newest listings the model learned)


class CurveInput(BaseModel):
    car: CarInput
    mileages: List[int] = Field(..., min_length=1, max_length=200)


class CurvePoint(BaseModel):
    mileage: int
    price: float
    low: Optional[float] = None     # 80% band at this mileage
    high: Optional[float] = None


class CurveResponse(BaseModel):
    points: List[CurvePoint]


class IdentifyCandidate(BaseModel):
    make: str
    model: str         # model line, the form's spelling
    confidence: float  # 0 to 1; not calibrated yet


class IdentifyResponse(BaseModel):
    found_car: bool
    sure: bool
    candidates: List[IdentifyCandidate]
