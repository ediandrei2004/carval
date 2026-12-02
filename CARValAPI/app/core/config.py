import os
import secrets
from pathlib import Path

APP_NAME = "CarVal API"
APP_VERSION = "1.1.0"

API_DIR = Path(__file__).resolve().parents[2]  # CARValAPI/
DATA_DIR = API_DIR / "data"                     # gitignored: the database, uploaded photos, the signing key
DATA_DIR.mkdir(exist_ok=True)

# SQLite for the thesis: one file, no server. SQLAlchemy keeps the code portable, so a MySQL or PostgreSQL address
# in CARVAL_DATABASE_URL switches it (e.g. "postgresql+psycopg://user:pass@localhost/carval") if the site ever goes public.
DATABASE_URL = os.environ.get("CARVAL_DATABASE_URL", f"sqlite:///{(DATA_DIR / 'carval.db').as_posix()}")

UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_PHOTO_MB = 15
MAX_PHOTOS_PER_LISTING = 30


def _secret_key() -> str:
    """The key that signs login tokens. Taken from CARVAL_SECRET_KEY, else created once and kept in data/ (never in
    git), so logins survive restarts but every installation has its own key."""
    if os.environ.get("CARVAL_SECRET_KEY"):
        return os.environ["CARVAL_SECRET_KEY"]
    path = DATA_DIR / "secret.key"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(48), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


SECRET_KEY = _secret_key()
TOKEN_DAYS = 14
COOKIE_NAME = "carval_session"
# The site (localhost:3000) and the API (localhost:8000) count as the same site, so a SameSite=Lax cookie travels with
# the site's requests. Secure stays off for plain-http localhost; turn it on (CARVAL_COOKIE_SECURE=1) behind https.
COOKIE_SECURE = os.environ.get("CARVAL_COOKIE_SECURE") == "1"
