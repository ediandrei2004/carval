from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["draft", "published", "sold"]


class ListingFields(BaseModel):
    """What a seller can set. The car fields are the valuation form's (the price model reads them)."""
    # the car
    manufacturer: str = Field(..., max_length=60)
    model: str = Field(..., max_length=80)
    variant: Optional[str] = Field(None, max_length=80)
    variant_tier: Optional[int] = Field(None, ge=0, le=3)
    generation: Optional[str] = Field(None, max_length=20)
    # up to the model's market year, like the form (lib/lookup.ts LAST_YEAR): newer cars have no price data
    year: int = Field(..., ge=1950, le=2025)
    mileage: int = Field(..., ge=0, le=2_000_000)
    engine: Optional[str] = Field(None, max_length=80)
    fuel_type: Optional[str] = Field(None, max_length=30)
    transmission: Optional[str] = Field(None, max_length=30)
    drivetrain: Optional[str] = Field(None, max_length=30)
    body_type: Optional[str] = Field(None, max_length=30)
    exterior_color: Optional[str] = Field(None, max_length=40)
    interior_color: Optional[str] = Field(None, max_length=40)
    shape: Optional[str] = Field(None, max_length=20)
    previous_owners: Optional[int] = Field(None, ge=0, le=50)
    # the seller's words
    title_line: Optional[str] = Field(None, max_length=160)
    description: Optional[str] = Field(None, max_length=20_000)
    highlights: Optional[str] = Field(None, max_length=10_000)
    equipment: Optional[str] = Field(None, max_length=10_000)
    modifications: Optional[str] = Field(None, max_length=10_000)
    service_history: Optional[str] = Field(None, max_length=10_000)
    known_flaws: Optional[str] = Field(None, max_length=10_000)
    city: Optional[str] = Field(None, max_length=80)
    country: Optional[str] = Field(None, min_length=2, max_length=2)
    asking_price: float = Field(..., gt=0, le=10_000_000)


class ListingCreate(ListingFields):
    status: Status = "draft"


class ListingUpdate(BaseModel):
    """Every field optional: only what's sent changes."""
    model_config = ConfigDict(extra="forbid")

    manufacturer: Optional[str] = Field(None, max_length=60)
    model: Optional[str] = Field(None, max_length=80)
    variant: Optional[str] = Field(None, max_length=80)
    variant_tier: Optional[int] = Field(None, ge=0, le=3)
    generation: Optional[str] = Field(None, max_length=20)
    year: Optional[int] = Field(None, ge=1950, le=2025)
    mileage: Optional[int] = Field(None, ge=0, le=2_000_000)
    engine: Optional[str] = Field(None, max_length=80)
    fuel_type: Optional[str] = Field(None, max_length=30)
    transmission: Optional[str] = Field(None, max_length=30)
    drivetrain: Optional[str] = Field(None, max_length=30)
    body_type: Optional[str] = Field(None, max_length=30)
    exterior_color: Optional[str] = Field(None, max_length=40)
    interior_color: Optional[str] = Field(None, max_length=40)
    shape: Optional[str] = Field(None, max_length=20)
    previous_owners: Optional[int] = Field(None, ge=0, le=50)
    title_line: Optional[str] = Field(None, max_length=160)
    description: Optional[str] = Field(None, max_length=20_000)
    highlights: Optional[str] = Field(None, max_length=10_000)
    equipment: Optional[str] = Field(None, max_length=10_000)
    modifications: Optional[str] = Field(None, max_length=10_000)
    service_history: Optional[str] = Field(None, max_length=10_000)
    known_flaws: Optional[str] = Field(None, max_length=10_000)
    city: Optional[str] = Field(None, max_length=80)
    country: Optional[str] = Field(None, min_length=2, max_length=2)
    asking_price: Optional[float] = Field(None, gt=0, le=10_000_000)
    status: Optional[Status] = None


class PhotoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    position: int
    width: Optional[int] = None
    height: Optional[int] = None


class Valuation(BaseModel):
    fair_price: Optional[float] = None
    range_low: Optional[float] = None
    range_high: Optional[float] = None
    typical_low: Optional[float] = None
    typical_high: Optional[float] = None
    verdict: Optional[str] = None
    difference_pct: Optional[float] = None
    support_level: Optional[str] = None
    valued_by: Optional[str] = None
    market_year: Optional[int] = None
    valued_at: Optional[datetime] = None


class ListingOut(ListingFields):
    id: int
    status: Status
    seller_name: str
    created_at: datetime
    updated_at: datetime
    photos: list[PhotoOut]
    valuation: Valuation
    is_owner: bool = False


class ListingCard(BaseModel):
    """The short form for grids: what a card shows."""
    id: int
    status: Status
    manufacturer: str
    model: str
    variant: Optional[str] = None
    year: int
    mileage: int
    engine: Optional[str] = None
    title_line: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    asking_price: float
    fair_price: Optional[float] = None
    verdict: Optional[str] = None
    difference_pct: Optional[float] = None
    cover_url: Optional[str] = None
    created_at: datetime


class ListingPage(BaseModel):
    items: list[ListingCard]
    total: int
    page: int
    page_size: int
