"""Contrôle d'accès à l'entrée : vérification HMAC + passage atomique VALIDE -> UTILISE."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError, UnprocessableError
from app.domain.enums import ScanResult, TicketStatus
from app.domain.qr_token import InvalidQrTokenError, verify_ticket
from app.domain.time_utils import already_scanned_message, ensure_utc, utcnow
from app.models import User
from app.repositories import ticket_repository
from app.schemas.ticket import ScanOut
from app.services import event_service


def scan(
    db: Session, organizer: User, event_id: int, token: str, now: datetime | None = None
) -> ScanOut:
    settings = get_settings()
    now = now or utcnow()
    event_service.get_owned(db, event_id, organizer)  # 404 / 403

    # 1) Signature : un QR falsifié ou recopié à la main est rejeté ici
    try:
        payload = verify_ticket(token, settings.qr_secret)
    except InvalidQrTokenError as err:
        raise UnprocessableError(
            "QR code invalide ou falsifié.", code=ScanResult.INVALID_SIGNATURE.value
        ) from err

    if payload.event_id != event_id:
        raise UnprocessableError(
            "Ce billet est pour un autre événement.", code=ScanResult.WRONG_EVENT.value
        )

    ticket = ticket_repository.get_by_code(db, payload.ticket_code)
    if ticket is None or ticket.event_id != event_id:
        raise NotFoundError("Billet inconnu.", code=ScanResult.UNKNOWN_TICKET.value)

    # 2) UPDATE ... WHERE status = 'VALIDE' : un seul scan peut gagner, même si
    #    deux portes scannent le même billet à la même milliseconde.
    if ticket_repository.mark_used(db, ticket.id, now=now, scanner_id=organizer.id):
        db.commit()
        return ScanOut(
            result=ScanResult.OK,
            message="Accès autorisé",
            holder_name=ticket.user.full_name,
            category_label=ticket.category.label,
            used_at=now,
        )

    # 3) Échec : on relit l'état réel pour expliquer pourquoi
    db.rollback()
    ticket = ticket_repository.get_by_code(db, payload.ticket_code)
    extra = {"holder_name": ticket.user.full_name, "category_label": ticket.category.label}
    if ticket.status == TicketStatus.UTILISE and ticket.used_at:
        raise ConflictError(
            already_scanned_message(ticket.used_at, settings.local_timezone),
            code=ScanResult.ALREADY_USED.value,
            extra={**extra, "used_at": ensure_utc(ticket.used_at).isoformat()},
        )
    raise ConflictError(
        "Billet annulé : accès refusé.", code=ScanResult.CANCELLED.value, extra=extra
    )
