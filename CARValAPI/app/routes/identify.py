from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.car_schema import IdentifyResponse
from app.services.identifier import identify_photo

router = APIRouter()

MAX_BYTES = 15 * 1024 * 1024


@router.post("/identify", response_model=IdentifyResponse)
def identify(photo: UploadFile = File(...)):
    """Read in memory only: the photo is never written to disk."""
    data = photo.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Photo is larger than 15 MB")
    try:
        return identify_photo(data)
    except ValueError:
        raise HTTPException(status_code=400, detail="That file doesn't look like a photo")
