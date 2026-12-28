"""Listing logic shared by the routes: pricing a listing with the model, saving photos, and shaping responses."""
import secrets
from datetime import datetime, timezone
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import UPLOAD_DIR
from app.models import Listing, ListingPhoto
from app.schemas.car_schema import CarInput
from app.schemas.listing_schema import ListingCard, ListingOut, PhotoOut, Valuation

# changing any of these re-runs the valuation; the seller's words don't affect the price
PRICED_FIELDS = {"manufacturer", "model", "variant", "variant_tier", "generation", "year", "mileage", "engine",
                 "fuel_type", "transmission", "drivetrain", "exterior_color", "interior_color", "shape", "asking_price"}
MAX_SIDE = 2400  # longest side kept for uploads; plenty for a full-width gallery


def value_listing(listing: Listing) -> None:
    """Ask the live price model about the listing and store its answer on the row. If the model can't price it (an
    input it rejects), the valuation is cleared rather than left stale."""
    from app.services.predictor import ACTIVE_CONFIG, predict_car_price
    car = CarInput(manufacturer=listing.manufacturer, model=listing.model, variant=listing.variant,
                   variant_tier=listing.variant_tier, generation=listing.generation, year=listing.year,
                   mileage=listing.mileage, engine=listing.engine, fuel_type=listing.fuel_type,
                   transmission=listing.transmission, drivetrain=listing.drivetrain,
                   exterior_color=listing.exterior_color, interior_color=listing.interior_color,
                   shape=listing.shape, asking_price=listing.asking_price)
    try:
        r = predict_car_price(car)
    except Exception:  # noqa: BLE001  (a listing must still save when the model can't price it)
        for field in ("fair_price", "range_low", "range_high", "typical_low", "typical_high", "verdict",
                      "difference_pct", "support_level", "valued_by", "market_year"):
            setattr(listing, field, None)
        listing.valued_at = datetime.now(timezone.utc)
        return
    listing.fair_price = round(r["predicted_price"], 2)
    listing.range_low, listing.range_high = r["price_range_low"], r["price_range_high"]
    listing.typical_low, listing.typical_high = r["typical_low"], r["typical_high"]
    deal = r.get("deal") or {}
    listing.verdict, listing.difference_pct = deal.get("verdict"), deal.get("difference_pct")
    listing.support_level = r["support"]["level"]
    listing.valued_by, listing.market_year = ACTIVE_CONFIG, r.get("market_year")
    listing.valued_at = datetime.now(timezone.utc)


def save_photo(listing: Listing, data: bytes, position: int) -> ListingPhoto:
    """Re-encode an upload as a clean JPEG under a random name. Re-encoding drops whatever the file carried besides
    the picture, including EXIF metadata such as the GPS position a phone records, and rejects non-images."""
    try:
        image = Image.open(BytesIO(data))
        image.verify()                     # catches truncated or fake image files
        image = Image.open(BytesIO(data))  # verify() leaves the object unusable, so open again
        image = ImageOps.exif_transpose(image).convert("RGB")  # keep the photo upright, then forget the metadata
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as err:
        raise ValueError("not a readable image") from err
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    name = f"{secrets.token_hex(16)}.jpg"
    image.save(UPLOAD_DIR / name, "JPEG", quality=88, optimize=True)
    return ListingPhoto(listing=listing, file_name=name, position=position, width=image.width, height=image.height)


def delete_photo_file(photo: ListingPhoto) -> None:
    (UPLOAD_DIR / photo.file_name).unlink(missing_ok=True)


def photo_url(photo: ListingPhoto) -> str:
    return f"/uploads/{photo.file_name}"


def to_out(listing: Listing, viewer_id: int | None) -> ListingOut:
    fields = {k: getattr(listing, k) for k in ListingOut.model_fields
              if hasattr(listing, k) and k not in {"photos", "valuation"}}
    return ListingOut(
        **fields,
        seller_name=listing.owner.display_name,
        photos=[PhotoOut(id=p.id, url=photo_url(p), position=p.position, width=p.width, height=p.height)
                for p in listing.photos],
        valuation=Valuation(**{k: getattr(listing, k) for k in Valuation.model_fields}),
        is_owner=viewer_id == listing.owner_id,
    )


def to_card(listing: Listing) -> ListingCard:
    cover = listing.photos[0] if listing.photos else None
    return ListingCard(**{k: getattr(listing, k) for k in ListingCard.model_fields if k != "cover_url"},
                       cover_url=photo_url(cover) if cover else None)
