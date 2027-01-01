"""Contrôle d'accès : 1er scan VALIDE -> UTILISE, 2e scan = alerte « Déjà scanné à HH:MM »."""

from app.domain.qr_token import sign_ticket
from tests.conftest import category_id, create_event, register


def _setup(client):
    orga = register(client, "club@estin.dz", role="ORGANIZER")
    event = create_event(client, orga)
    amine = register(client, "amine@estin.dz", name="Amine Benali")
    ticket = client.post(
        f"/events/{event['id']}/tickets",
        json={"category_id": category_id(event, "ETUDIANT")},
        headers=amine,
    ).json()
    return orga, event, amine, ticket


def test_first_scan_ok_second_scan_rejected(client):
    orga, event, amine, ticket = _setup(client)
    url = f"/events/{event['id']}/scan"

    first = client.post(url, json={"token": ticket["qr_token"]}, headers=orga)
    assert first.status_code == 200, first.text
    assert first.json()["result"] == "OK"
    assert first.json()["holder_name"] == "Amine Benali"

    second = client.post(url, json={"token": ticket["qr_token"]}, headers=orga)
    assert second.status_code == 409
    body = second.json()
    assert body["code"] == "ALREADY_USED"
    assert body["detail"].startswith("Déjà scanné à ")
    assert body["holder_name"] == "Amine Benali"

    # Le billet est désormais UTILISE (et plus de QR affiché)
    mine = client.get(f"/tickets/{ticket['id']}", headers=amine).json()
    assert mine["status"] == "UTILISE" and mine["used_at"] and mine["qr_token"] is None
    # Un billet utilisé ne peut plus être annulé
    assert client.post(f"/tickets/{ticket['id']}/cancel", headers=amine).status_code == 409


def test_forged_or_foreign_qr_codes_are_rejected(client):
    orga, event, _, ticket = _setup(client)
    url = f"/events/{event['id']}/scan"

    forged = sign_ticket(ticket["code"], event["id"], "pas-la-bonne-cle")
    resp = client.post(url, json={"token": forged}, headers=orga)
    assert resp.status_code == 422
    assert resp.json()["code"] == "INVALID_SIGNATURE"

    tampered = ticket["qr_token"][:-3] + (
        "AAA" if not ticket["qr_token"].endswith("AAA") else "BBB"
    )
    assert client.post(url, json={"token": tampered}, headers=orga).status_code == 422

    other_event = create_event(client, orga, title="Autre événement")
    resp = client.post(
        f"/events/{other_event['id']}/scan", json={"token": ticket["qr_token"]}, headers=orga
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "WRONG_EVENT"


def test_only_the_event_organizer_can_scan(client):
    _, event, amine, ticket = _setup(client)
    url = f"/events/{event['id']}/scan"
    other_orga = register(client, "other@estin.dz", role="ORGANIZER")

    assert (
        client.post(url, json={"token": ticket["qr_token"]}, headers=other_orga).status_code == 403
    )
    assert client.post(url, json={"token": ticket["qr_token"]}, headers=amine).status_code == 403
    assert client.post(url, json={"token": ticket["qr_token"]}).status_code == 401


def test_cancelled_ticket_is_refused_at_the_door(client):
    orga, event, amine, ticket = _setup(client)
    client.post(f"/tickets/{ticket['id']}/cancel", headers=amine)
    resp = client.post(
        f"/events/{event['id']}/scan", json={"token": ticket["qr_token"]}, headers=orga
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "CANCELLED"
