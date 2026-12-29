import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

TEST_DB = ROOT / "data" / "test_caremodel.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["SQLITE_FALLBACK_URL"] = f"sqlite:///{TEST_DB}"
os.environ["LLM_PROVIDER"] = "demo"
os.environ["LLM_API_KEY"] = ""
os.environ["UPLOAD_DIR"] = str(ROOT / "data" / "test_uploads")
os.environ["SECRET_KEY"] = "test-secret-key"

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.db import Base, init_engine, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_demo  # noqa: E402
from app.db import SessionLocal  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    TEST_DB.parent.mkdir(parents=True, exist_ok=True)
    if TEST_DB.exists():
        TEST_DB.unlink()
    init_engine(f"sqlite:///{TEST_DB}")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo(db)
    finally:
        db.close()
    yield


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def demo_token(client):
    response = client.post("/api/auth/login", json={"email": "demo@caremodel.ai", "password": "CareModelDemo123!"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture()
def auth_header(demo_token):
    return {"Authorization": f"Bearer {demo_token}"}
