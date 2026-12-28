"""The database connection: SQLAlchemy 2.0 with SQLite by default (app/core/config.py, DATABASE_URL)."""
from collections.abc import Iterator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import DATABASE_URL

_sqlite = DATABASE_URL.startswith("sqlite")
# FastAPI serves requests from several threads; SQLite allows that once told so
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if _sqlite else {})

if _sqlite:
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(conn, _):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")   # SQLite ignores foreign keys unless asked, so deletes would orphan rows
        cur.execute("PRAGMA journal_mode=WAL")  # readers don't block the writer
        cur.close()

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """One session per request (a FastAPI dependency), closed afterwards even if the request fails."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Creates the tables on first start. Fine for a thesis; a live site would use migrations (Alembic)."""
    from app import models  # noqa: F401  (registers the tables on Base)
    Base.metadata.create_all(engine)
    # columns added after the first databases existed: create_all only creates whole tables
    if "shape" not in {c["name"] for c in inspect(engine).get_columns("listings")}:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE listings ADD COLUMN shape VARCHAR(20)"))
