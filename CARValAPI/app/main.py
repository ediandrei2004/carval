from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import APP_NAME, APP_VERSION, UPLOAD_DIR
from app.db import init_db
from app.routes.auth import router as auth_router
from app.routes.identify import router as identify_router
from app.routes.listings import router as listings_router
from app.routes.predict import router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()  # creates the tables on first start
    yield


app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)

# The site's origins. allow_credentials lets the browser send the login cookie with the site's requests; with
# credentials the origins must be listed exactly (no "*").
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(identify_router)
app.include_router(auth_router)
app.include_router(listings_router)
# listing photos, re-encoded on upload (app/services/listings.py save_photo), served as plain files
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
