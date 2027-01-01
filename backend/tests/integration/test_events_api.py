"""Événements : recherche, brouillons, statistiques du tableau de bord organisateur."""

from tests.conftest import category_id, create_event, register


def test_search_and_draft_visibility(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    create_event(client, orga, title="Hackathon IA", location_name="ESTIN Amizour")
    draft = create_event(client, orga, title="Atelier secret", is_published=False)

    assert [e["title"] for e in client.get("/events", params={"q": "hackathon"}).json()] == [
        "Hackathon IA"
    ]
    assert len(client.get("/events", params={"q": "amizour"}).json()) == 1
    # Brouillon : absent de la liste, 404 pour le public, visible par son organisateur
    assert all(e["id"] != draft["id"] for e in client.get("/events").json())
    assert client.get(f"/events/{draft['id']}").status_code == 404
    assert client.get(f"/events/{draft['id']}", headers=orga).status_code == 200
    amine = register(client, "amine@estin.dz")
    booking = client.post(
        f"/events/{draft['id']}/tickets",
        json={"category_id": category_id(draft, "STANDARD")},
        headers=amine,
    )
    assert booking.status_code == 404


def test_organizer_dashboard_stats(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    amine = register(client, "amine@estin.dz")
    ticket = client.post(
        f"/events/{event['id']}/tickets",
        json={"category_id": category_id(event, "ETUDIANT")},
        headers=amine,
    ).json()
    client.post(f"/events/{event['id']}/scan", json={"token": ticket["qr_token"]}, headers=orga)

    mine = client.get("/events/mine", headers=orga).json()
    assert len(mine) == 1
    assert mine[0]["total_quota"] == 9
    assert mine[0]["total_sold"] == 1
    assert mine[0]["total_scanned"] == 1
    assert client.get("/events/mine", headers=amine).status_code == 403


def test_update_event_rules(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    url = f"/events/{event['id']}"

    renamed = client.patch(url, json={"title": "  Nouveau titre  "}, headers=orga)
    assert renamed.json()["title"] == "Nouveau titre"
    outdoor = client.patch(url, json={"is_outdoor": True}, headers=orga)
    assert outdoor.status_code == 200 and outdoor.json()["is_outdoor"] is True
    bad_dates = client.patch(url, json={"ends_at": event["starts_at"]}, headers=orga)
    assert bad_dates.status_code == 422
    unknown_cat = client.patch(url, json={"categories": [{"id": 999, "quota": 5}]}, headers=orga)
    assert unknown_cat.status_code == 404
    assert client.delete(url, headers=orga).status_code == 204
    assert client.get(url).status_code == 404
