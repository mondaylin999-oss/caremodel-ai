from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import ROOT_DIR, get_settings


class Base(DeclarativeBase):
    pass


def _sqlite_connect(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def resolve_database_url() -> str:
    settings = get_settings()
    url = (settings.database_url or "").strip()
    if url.startswith("postgresql"):
        try:
            probe = create_engine(url, pool_pre_ping=True)
            with probe.connect() as conn:
                conn.execute(text("SELECT 1"))
            probe.dispose()
            return url
        except Exception:
            pass
    fallback = settings.sqlite_fallback_url
    if fallback.startswith("sqlite:///"):
        db_path = Path(fallback.replace("sqlite:///", "", 1))
        if not db_path.is_absolute():
            db_path = ROOT_DIR / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_path}"
    return fallback


def make_engine(url: str | None = None) -> Engine:
    resolved = url or resolve_database_url()
    connect_args = {"check_same_thread": False} if resolved.startswith("sqlite") else {}
    engine = create_engine(resolved, pool_pre_ping=True, connect_args=connect_args)
    if resolved.startswith("sqlite"):
        event.listen(engine, "connect", _sqlite_connect)
    return engine


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_engine(url: str | None = None) -> None:
    global engine, SessionLocal
    engine = make_engine(url)
    SessionLocal.configure(bind=engine)
