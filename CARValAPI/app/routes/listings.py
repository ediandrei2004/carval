"""Listings: anyone can browse published ones; only the owner can create, edit, delete or add photos to theirs."""
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import MAX_PHOTO_MB, MAX_PHOTOS_PER_LISTING
from app.db import get_db
from app.models import Listing, ListingPhoto, User
from app.schemas.listing_schema import ListingCreate, ListingOut, ListingPage, ListingUpdate, PhotoOut
from app.security import current_user, optional_user
from app.services.listings import (PRICED_FIELDS, delete_photo_file, photo_url, save_photo, to_card, to_out,
                                   value_listing)

router = APIRouter(prefix="/listings", tags=["listings"])
Sort = Literal["newest", "price_low", "price_high", "best_deal"]


def _owned(listing_id: int, user: User, db: Session) -> Listing:
    """The listing if this user owns it. Someone else's listing answers 404 like a missing one, so ids can't be
    probed for which listings exist."""
    listing = db.get(Listing, listing_id)
    if listing is None or listing.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    return listing


@router.get("", response_model=ListingPage)
def browse(q: str | None = Query(None, max_length=80, description="brand or model, e.g. 'audi a5'"),
           make: str | None = Query(None, max_length=60), model: str | None = Query(None, max_length=80),
           sort: Sort = "newest", page: int = Query(1, ge=1), page_size: int = Query(24, ge=1, le=60),
           db: Session = Depends(get_db)):
    """Published listings for the browse grid, newest first by default."""
    stmt = select(Listing).where(Listing.status == "published")
    if make:
        stmt = stmt.where(func.lower(Listing.manufacturer) == make.lower())
    if model:
        stmt = stmt.where(func.lower(Listing.model) == model.lower())
    for word in (q or "").lower().split():  # every word must match the brand, model or version
        like = f"%{word}%"
        stmt = stmt.where(or_(func.lower(Listing.manufacturer).like(like), func.lower(Listing.model).like(like),
                              func.lower(Listing.variant).like(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = {"newest": Listing.created_at.desc(), "price_low": Listing.asking_price.asc(),
             "price_high": Listing.asking_price.desc(),
             "best_deal": Listing.difference_pct.asc().nulls_last()}[sort]
    rows = db.scalars(stmt.options(selectinload(Listing.photos)).order_by(order)
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return ListingPage(items=[to_card(r) for r in rows], total=total, page=page, page_size=page_size)


@router.get("/mine", response_model=list[ListingOut])
def my_listings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Listing).where(Listing.owner_id == user.id)
                      .options(selectinload(Listing.photos)).order_by(Listing.updated_at.desc())).all()
    return [to_out(r, user.id) for r in rows]


@router.get("/{listing_id}", response_model=ListingOut)
def view(listing_id: int, viewer: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    listing = db.get(Listing, listing_id)
    # drafts are only visible to their owner
    if listing is None or (listing.status == "draft" and (viewer is None or viewer.id != listing.owner_id)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    return to_out(listing, viewer.id if viewer else None)


@router.post("", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def create(data: ListingCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = Listing(owner_id=user.id, **data.model_dump())
    listing.country = listing.country.upper() if listing.country else None
    value_listing(listing)
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return to_out(listing, user.id)


@router.patch("/{listing_id}", response_model=ListingOut)
def update(listing_id: int, data: ListingUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = _owned(listing_id, user, db)
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if key in {"manufacturer", "model", "year", "mileage", "asking_price"} and value is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{key} can't be empty")
        setattr(listing, key, value.upper() if key == "country" and value else value)
    if PRICED_FIELDS & changes.keys():
        value_listing(listing)
    db.commit()
    db.refresh(listing)
    return to_out(listing, user.id)


@router.delete("/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(listing_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = _owned(listing_id, user, db)
    files = list(listing.photos)
    db.delete(listing)
    db.commit()
    for photo in files:  # files go after the rows, so a failed commit never leaves rows pointing at missing files
        delete_photo_file(photo)


@router.post("/{listing_id}/photos", response_model=list[PhotoOut], status_code=status.HTTP_201_CREATED)
async def add_photos(listing_id: int, photos: list[UploadFile] = File(...), user: User = Depends(current_user),
                     db: Session = Depends(get_db)):
    listing = _owned(listing_id, user, db)
    if len(listing.photos) + len(photos) > MAX_PHOTOS_PER_LISTING:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"A listing can have at most {MAX_PHOTOS_PER_LISTING} photos")
    added = []
    next_position = max((p.position for p in listing.photos), default=-1) + 1
    for upload in photos:
        data = await upload.read(MAX_PHOTO_MB * 1024 * 1024 + 1)
        if len(data) > MAX_PHOTO_MB * 1024 * 1024:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Photos can be at most {MAX_PHOTO_MB} MB")
        try:
            photo = save_photo(listing, data, next_position)
        except ValueError as err:
            for done in added:  # no half-finished uploads: remove the files already written
                delete_photo_file(done)
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{upload.filename}: {err}") from err
        added.append(photo)
        next_position += 1
    db.add_all(added)
    db.commit()
    return [PhotoOut(id=p.id, url=photo_url(p), position=p.position, width=p.width, height=p.height) for p in added]


@router.put("/{listing_id}/photos/order", response_model=list[PhotoOut])
def reorder_photos(listing_id: int, photo_ids: list[int], user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    """The photos in their new order (all of them, ids only); the first becomes the cover."""
    listing = _owned(listing_id, user, db)
    if sorted(photo_ids) != sorted(p.id for p in listing.photos):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Send every photo id of this listing exactly once")
    by_id = {p.id: p for p in listing.photos}
    for position, pid in enumerate(photo_ids):
        by_id[pid].position = position
    db.commit()
    return [PhotoOut(id=p.id, url=photo_url(p), position=p.position, width=p.width, height=p.height)
            for p in sorted(listing.photos, key=lambda p: p.position)]


@router.delete("/{listing_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_photo(listing_id: int, photo_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = _owned(listing_id, user, db)
    photo = db.get(ListingPhoto, photo_id)
    if photo is None or photo.listing_id != listing.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo not found")
    db.delete(photo)
    db.commit()
    delete_photo_file(photo)
