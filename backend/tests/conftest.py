"""Configuration pytest.

Base de test :
- par défaut, un fichier SQLite jetable (aucune installation requise) ;
- en CI, TEST_DATABASE_URL pointe vers un vrai PostgreSQL (service GitHub Actions),
  ce qui active aussi les tests de concurrence marqués @pytest.mark.postgres.

Les variables d'environnement DOIVENT être posées avant d'importer l'application.
"""

import os
from pathlib import Path

_TEST_DB = Path(__file__).parent / "test_eventcheck.db"
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_TEST_DB}")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-at-least-32-bytes-long!")
os.environ.setdefault("QR_SECRET", "test-qr-secret-at-least-32-bytes-long!!")
os.environ.setdefault("BCRYPT_ROUNDS", "4")  # hachage rapide en test

from datetime import timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401
from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.rate_limit import auth_limiter  # noqa: E402
from app.domain.time_utils import utcnow  # noqa: E402
from app.main import app  # noqa: E402

IS_POSTGRES = get_settings().database_url.startswith("postgresql")


def pytest_collection_modifyitems(config, items):
    if IS_POSTGRES:
        return
    skip = pytest.mark.skip(reason="nécessite PostgreSQL (définir TEST_DATABASE_URL)")
    for item in items:
        if "postgres" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def db_schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(db_schema):
    auth_limiter.reset()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db(db_schema):
    session = SessionLocal()
    yield session
    session.close()


# ---------- helpers ----------


def register(client: TestClient, email: str, role: str = "PARTICIPANT", name: str = "Test User"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "full_name": name, "password": "Passw0rd!", "role": role},
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def event_payload(**overrides):
    starts = utcnow() + timedelta(days=2)
    payload = {
        "title": "Conférence Cybersécurité",
        "description": "Talk + atelier",
        "location_name": "ESTIN Amizour",
        "latitude": 36.64,
        "longitude": 4.91,
        "is_outdoor": False,
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=3)).isoformat(),
        "categories": [
            {"type": "STANDARD", "price": "200.00", "quota": 2},
            {"type": "ETUDIANT", "price": "0", "quota": 5},
            {"type": "STAFF", "price": "0", "quota": 2},
        ],
    }
    payload.update(overrides)
    return payload


def create_event(client: TestClient, headers: dict, **overrides) -> dict:
    resp = client.post("/events", json=event_payload(**overrides), headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


def category_id(event: dict, type_: str) -> int:
    return next(c["id"] for c in event["categories"] if c["type"] == type_)
