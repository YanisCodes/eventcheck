"""Durcissement : brute-force bloqué, en-têtes de sécurité, export CSV des participants."""

from app.core.config import get_settings
from tests.conftest import category_id, create_event, register


def test_login_bruteforce_is_rate_limited(client):
    register(client, "amine@estin.dz")  # 1 appel /auth/register (compteur séparé)
    limit = get_settings().auth_rate_limit
    bad = {"email": "amine@estin.dz", "password": "mauvais-mdp-1"}

    statuses = [client.post("/auth/login", json=bad).status_code for _ in range(limit)]
    assert statuses == [401] * limit

    blocked = client.post("/auth/login", json=bad)
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "RATE_LIMITED"
    assert int(blocked.headers["Retry-After"]) >= 1


def test_security_headers_and_request_id(client):
    resp = client.get("/health", headers={"X-Request-ID": "demo-123"})
    assert resp.headers["X-Request-ID"] == "demo-123"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert len(client.get("/events").headers["X-Request-ID"]) == 12


def test_attendees_csv_export(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    hacker = register(client, "evil@gmail.com", name="=HYPERLINK(1)")
    client.post(
        f"/events/{event['id']}/tickets",
        json={"category_id": category_id(event, "STANDARD")},
        headers=hacker,
    )

    resp = client.get(f"/events/{event['id']}/attendees.csv", headers=orga)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "attachment" in resp.headers["content-disposition"]
    lines = resp.text.lstrip("﻿").strip().splitlines()
    assert lines[0].startswith("billet;nom;email")
    assert "'=HYPERLINK(1)" in lines[1]  # injection de formule neutralisée

    other = register(client, "other@estin.dz", role="ORGANIZER")
    assert client.get(f"/events/{event['id']}/attendees.csv", headers=other).status_code == 403
