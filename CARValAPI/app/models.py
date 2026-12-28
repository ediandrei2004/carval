"""Database tables: accounts, their car listings, and each listing's photos."""
from datetime import datetime, timezone

from sqlalchemy import Float, ForeignKey, Integer, String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)  # stored lower-case
    password_hash: Mapped[str] = mapped_column(String(255))                  # Argon2, never the password itself
    display_name: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    listings: Mapped[list["Listing"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Listing(Base):
    """A car for sale. The car fields mirror the valuation form (they're what the price model reads), the seller
    fields are free text, and the valuation fields are the model's answer stored at the last save."""
    __tablename__ = "listings"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="draft", index=True)  # draft · published · sold
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    # the car, in the valuation form's vocabulary
    manufacturer: Mapped[str] = mapped_column(String(60), index=True)
    model: Mapped[str] = mapped_column(String(80), index=True)  # model line ("A5")
    variant: Mapped[str | None] = mapped_column(String(80))      # version chip ("S5")
    variant_tier: Mapped[int | None] = mapped_column(Integer)
    generation: Mapped[str | None] = mapped_column(String(20))
    year: Mapped[int] = mapped_column(Integer, index=True)
    mileage: Mapped[int] = mapped_column(Integer)
    engine: Mapped[str | None] = mapped_column(String(80))       # the form's engine label ("2.0L 4-cyl petrol · 252 HP")
    fuel_type: Mapped[str | None] = mapped_column(String(30))
    transmission: Mapped[str | None] = mapped_column(String(30))
    drivetrain: Mapped[str | None] = mapped_column(String(30))
    body_type: Mapped[str | None] = mapped_column(String(30))
    exterior_color: Mapped[str | None] = mapped_column(String(40))
    interior_color: Mapped[str | None] = mapped_column(String(40))
    shape: Mapped[str | None] = mapped_column(String(20))        # the form's shape answer ("sportback")
    previous_owners: Mapped[int | None] = mapped_column(Integer)

    # the seller's words
    title_line: Mapped[str | None] = mapped_column(String(160))  # the one line of key facts under the title
    description: Mapped[str | None] = mapped_column(Text)
    highlights: Mapped[str | None] = mapped_column(Text)
    equipment: Mapped[str | None] = mapped_column(Text)
    modifications: Mapped[str | None] = mapped_column(Text)
    service_history: Mapped[str | None] = mapped_column(Text)
    known_flaws: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(80))
    country: Mapped[str | None] = mapped_column(String(2))       # ISO code ("RO")
    asking_price: Mapped[float] = mapped_column(Float)            # EUR

    # the model's valuation at the last save (re-run whenever the car or the asking price changes)
    fair_price: Mapped[float | None] = mapped_column(Float)
    range_low: Mapped[float | None] = mapped_column(Float)        # calibrated 80% band
    range_high: Mapped[float | None] = mapped_column(Float)
    typical_low: Mapped[float | None] = mapped_column(Float)      # calibrated 50% band
    typical_high: Mapped[float | None] = mapped_column(Float)
    verdict: Mapped[str | None] = mapped_column(String(24))       # good deal, fair, overpriced, ...
    difference_pct: Mapped[float | None] = mapped_column(Float)   # asking vs fair price
    support_level: Mapped[str | None] = mapped_column(String(20))
    valued_by: Mapped[str | None] = mapped_column(String(20))     # model version, e.g. "eu_v8"
    market_year: Mapped[int | None] = mapped_column(Integer)
    valued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    owner: Mapped[User] = relationship(back_populates="listings")
    photos: Mapped[list["ListingPhoto"]] = relationship(back_populates="listing", cascade="all, delete-orphan",
                                                         order_by="ListingPhoto.position")


class ListingPhoto(Base):
    __tablename__ = "listing_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), index=True)
    file_name: Mapped[str] = mapped_column(String(80))  # random name on disk, never the uploader's file name
    position: Mapped[int] = mapped_column(Integer, default=0)  # 0 = cover photo
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)

    listing: Mapped[Listing] = relationship(back_populates="photos")
