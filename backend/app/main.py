import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[2]
BACKEND = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(BACKEND)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.config import get_settings
from app.db import Base, engine, SessionLocal
from app.routers import auth, dashboard, datasets, files, models, projects, reviews, workflows
from app.seed import seed_demo

settings = get_settings()
app = FastAPI(
    title="CareModel AI",
    description="Healthcare data modeling and validation factory. Prototype only; not a certified clinical system.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(files.router)
app.include_router(datasets.router)
app.include_router(workflows.router)
app.include_router(models.router)
app.include_router(reviews.router)
app.include_router(dashboard.router)


@app.on_event("startup")
def on_startup() -> None:
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo(db)
    finally:
        db.close()


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "demo_mode": not settings.live_llm_configured,
        "live_llm_configured": settings.live_llm_configured,
    }
