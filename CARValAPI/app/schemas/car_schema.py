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

    engine: Optional[str] = Field(None, example="3.0L Diesel")
    transmission: Optional[str] = Field(None, example="Automatic")
    drivetrain: Optional[str] = Field(None, example="All-wheel Drive")
    fuel_type: Optional[str] = Field(None, example="Gasoline")
    exterior_color: Optional[str] = Field(None, example="Black")
    interior_color: Optional[str] = Field(None, example="Beige")


class PredictionResponse(BaseModel):
    predicted_price: float
    price_range_low: float
    price_range_high: float
    confidence: float
    explanations: List[str]


class CurveInput(BaseModel):
    car: CarInput
    mileages: List[int] = Field(..., min_length=1, max_length=200)


class CurvePoint(BaseModel):
    mileage: int
    price: float


class CurveResponse(BaseModel):
    points: List[CurvePoint]