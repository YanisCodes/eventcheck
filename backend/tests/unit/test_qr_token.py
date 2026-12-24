import pytest

from app.domain.qr_token import InvalidQrTokenError, sign_ticket, verify_ticket

SECRET = "unit-test-secret"


def test_signed_token_roundtrip():
    token = sign_ticket("abc123", 42, SECRET)
    payload = verify_ticket(token, SECRET)
    assert payload.ticket_code == "abc123"
    assert payload.event_id == 42


def test_tampered_payload_is_rejected():
    """Changer l'id d'événement dans le QR (sans la clé) invalide la signature."""
    token = sign_ticket("abc123", 42, SECRET)
    forged_body = sign_ticket("abc123", 43, "attacker-secret").split(".")[1]
    prefix, _, signature = token.split(".")
    with pytest.raises(InvalidQrTokenError):
        verify_ticket(f"{prefix}.{forged_body}.{signature}", SECRET)


def test_wrong_secret_is_rejected():
    token = sign_ticket("abc123", 42, "another-secret")
    with pytest.raises(InvalidQrTokenError):
        verify_ticket(token, SECRET)


@pytest.mark.parametrize("garbage", ["", "hello", "EC1.only-two", "XX1.a.b", "a" * 600])
def test_malformed_tokens_are_rejected(garbage):
    with pytest.raises(InvalidQrTokenError):
        verify_ticket(garbage, SECRET)
