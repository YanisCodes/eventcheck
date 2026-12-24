"""Jeton signé contenu dans le QR Code d'un billet (logique pure).

Format : ``EC1.<payload_b64url>.<signature_b64url>``
- payload   = JSON compact {"tid": <code public du billet>, "eid": <id événement>}
- signature = HMAC-SHA256(clé QR_SECRET, "EC1." + payload_b64url)

Le QR ne contient aucune donnée personnelle. Sans la clé serveur, impossible de
fabriquer un billet valide ; toute modification d'un octet invalide la signature.
"""

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass

PREFIX = "EC1"


class InvalidQrTokenError(Exception):
    pass


@dataclass(frozen=True)
class QrPayload:
    ticket_code: str
    event_id: int


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _sign(message: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), message.encode("ascii"), hashlib.sha256).digest()
    return _b64encode(digest)


def sign_ticket(ticket_code: str, event_id: int, secret: str) -> str:
    payload = json.dumps({"tid": ticket_code, "eid": event_id}, separators=(",", ":"))
    body = f"{PREFIX}.{_b64encode(payload.encode('utf-8'))}"
    return f"{body}.{_sign(body, secret)}"


def verify_ticket(token: str, secret: str) -> QrPayload:
    """Retourne le contenu si la signature est valide, sinon lève InvalidQrTokenError."""
    if not token or len(token) > 512:
        raise InvalidQrTokenError("Jeton vide ou trop long")
    parts = token.strip().split(".")
    if len(parts) != 3 or parts[0] != PREFIX:
        raise InvalidQrTokenError("Format de jeton inconnu")

    body = f"{parts[0]}.{parts[1]}"
    expected = _sign(body, secret)
    # comparaison à temps constant (anti timing-attack)
    if not hmac.compare_digest(expected, parts[2]):
        raise InvalidQrTokenError("Signature invalide")

    try:
        data = json.loads(_b64decode(parts[1]))
        return QrPayload(ticket_code=str(data["tid"]), event_id=int(data["eid"]))
    except (ValueError, KeyError, TypeError) as exc:
        raise InvalidQrTokenError("Contenu du jeton illisible") from exc
