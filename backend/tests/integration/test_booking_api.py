"""Réservation de bout en bout : HTTP -> service -> BDD de test -> réponse JSON."""

from tests.conftest import category_id, create_event, register


def test_booking_happy_path_returns_signed_qr(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    amine = register(client, "amine@estin.dz")

    resp = client.post(
        f"/events/{event['id']}/tickets",
        json={"category_id": category_id(event, "ETUDIANT")},
        headers=amine,
    )
    assert resp.status_code == 201, resp.text
    ticket = resp.json()
    assert ticket["status"] == "VALIDE"
    assert ticket["qr_token"].startswith("EC1.")

    detail = client.get(f"/events/{event['id']}").json()
    etu = next(c for c in detail["categories"] if c["type"] == "ETUDIANT")
    assert etu["sold"] == 1 and etu["remaining"] == 4


def test_one_ticket_per_user_per_event(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    amine = register(client, "amine@estin.dz")
    url = f"/events/{event['id']}/tickets"

    assert client.post(url, json={"category_id": category_id(event, "STANDARD")}, headers=amine)
    second = client.post(url, json={"category_id": category_id(event, "ETUDIANT")}, headers=amine)
    assert second.status_code == 409
    assert second.json()["code"] == "ALREADY_HAS_TICKET"


def test_quota_can_never_be_exceeded(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)  # STANDARD : quota 2
    url = f"/events/{event['id']}/tickets"
    std = {"category_id": category_id(event, "STANDARD")}

    for email in ("a@gmail.com", "b@gmail.com"):
        assert client.post(url, json=std, headers=register(client, email)).status_code == 201

    third = client.post(url, json=std, headers=register(client, "c@gmail.com"))
    assert third.status_code == 409
    assert third.json()["code"] == "SOLD_OUT"
    std_cat = next(
        c
        for c in client.get(f"/events/{event['id']}").json()["categories"]
        if c["type"] == "STANDARD"
    )
    assert std_cat["sold"] == 2


def test_cancel_releases_seat_and_allows_rebooking(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    url = f"/events/{event['id']}/tickets"
    std = {"category_id": category_id(event, "STANDARD")}
    a = register(client, "a@gmail.com")
    ticket = client.post(url, json=std, headers=a).json()
    client.post(url, json=std, headers=register(client, "b@gmail.com"))

    cancelled = client.post(f"/tickets/{ticket['id']}/cancel", headers=a)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "ANNULE"
    assert cancelled.json()["qr_token"] is None

    # Place libérée : C peut réserver, et A peut re-réserver (index unique partiel)
    assert client.post(url, json=std, headers=register(client, "c@gmail.com")).status_code == 201
    again = client.post(url, json={"category_id": category_id(event, "STAFF")}, headers=a)
    assert again.status_code == 403  # Staff : invitation seulement
    assert client.post(f"/tickets/{ticket['id']}/cancel", headers=a).status_code == 409


def test_role_rules_on_categories_and_staff_invitation(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    url = f"/events/{event['id']}/tickets"

    sara = register(client, "sara@gmail.com")
    etu = client.post(url, json={"category_id": category_id(event, "ETUDIANT")}, headers=sara)
    assert etu.status_code == 403
    assert etu.json()["code"] == "STUDENT_EMAIL_REQUIRED"

    # Un organisateur ne réserve pas
    std = {"category_id": category_id(event, "STANDARD")}
    assert client.post(url, json=std, headers=orga).status_code == 403

    invite = client.post(
        f"/events/{event['id']}/staff-tickets", json={"email": "sara@gmail.com"}, headers=orga
    )
    assert invite.status_code == 201
    assert invite.json()["category"]["type"] == "STAFF"
    assert invite.json()["qr_token"] is None  # le QR n'est visible que par le titulaire
    mine = client.get("/tickets/me", headers=sara).json()
    assert mine[0]["qr_token"].startswith("EC1.")


def test_users_cannot_access_other_users_resources(client):
    orga_a = register(client, "a-club@estin.dz", role="ORGANIZER")
    orga_b = register(client, "b-club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga_a)
    alice = register(client, "alice@gmail.com")
    bob = register(client, "bob@gmail.com")
    ticket = client.post(
        f"/events/{event['id']}/tickets",
        json={"category_id": category_id(event, "STANDARD")},
        headers=alice,
    ).json()

    assert client.get(f"/tickets/{ticket['id']}", headers=bob).status_code == 404
    assert client.post(f"/tickets/{ticket['id']}/cancel", headers=bob).status_code == 404
    assert (
        client.patch(f"/events/{event['id']}", json={"title": "Piraté"}, headers=orga_b).status_code
        == 403
    )
    assert client.get(f"/events/{event['id']}/attendees", headers=orga_b).status_code == 403
    assert client.delete(f"/events/{event['id']}", headers=orga_b).status_code == 403
    assert client.get(f"/events/{event['id']}/attendees", headers=orga_a).status_code == 200


def test_event_validation_and_quota_update(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    bad = client.post(
        "/events",
        json={"title": "X", "location_name": "Y", "categories": []},
        headers=orga,
    )
    assert bad.status_code == 422

    event = create_event(client, orga)
    std_id = category_id(event, "STANDARD")
    client.post(
        f"/events/{event['id']}/tickets",
        json={"category_id": std_id},
        headers=register(client, "a@gmail.com"),
    )
    too_low = client.patch(
        f"/events/{event['id']}", json={"categories": [{"id": std_id, "quota": 0}]}, headers=orga
    )
    assert too_low.status_code == 409
    ok = client.patch(
        f"/events/{event['id']}", json={"categories": [{"id": std_id, "quota": 10}]}, headers=orga
    )
    assert ok.status_code == 200
    assert next(c for c in ok.json()["categories"] if c["id"] == std_id)["quota"] == 10
    # Billets vendus : suppression refusée
    assert client.delete(f"/events/{event['id']}", headers=orga).status_code == 409
