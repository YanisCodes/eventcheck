"""Réservation de billets : zéro surbooking + 1 billet actif par utilisateur et par événement."""

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, UnprocessableError
from app.domain.booking_rules import BookingContext, BookingRuleError, can_cancel
from app.domain.booking_rules import check_booking_allowed as check_rules
from app.domain.enums import CategoryType, TicketStatus, UserRole
from app.domain.qr_token import sign_ticket
from app.domain.ticket_state import can_transition
from app.domain.time_utils import utcnow
from app.models import Ticket, User
from app.repositories import event_repository, ticket_repository, user_repository
from app.schemas.ticket import TicketCategoryOut, TicketEventOut, TicketOut

_RULE_ERRORS = {
    "NOT_PUBLISHED": NotFoundError,
    "EVENT_STARTED": ConflictError,
    "STAFF_ONLY": ForbiddenError,
    "STUDENT_EMAIL_REQUIRED": ForbiddenError,
}


def book(
    db: Session,
    user: User,
    event_id: int,
    category_id: int,
    *,
    via_staff_invitation: bool = False,
    now: datetime | None = None,
) -> Ticket:
    now = now or utcnow()
    event = event_repository.get(db, event_id)
    if event is None:
        raise NotFoundError("Événement introuvable.")
    category = next((c for c in event.categories if c.id == category_id), None)
    if category is None:
        raise NotFoundError("Catégorie de billet introuvable pour cet événement.")

    # 1) Règles métier pures (avant toute écriture)
    try:
        check_rules(
            BookingContext(
                category_type=category.type,
                event_starts_at=event.starts_at,
                event_published=event.is_published,
                user_email=user.email,
                via_staff_invitation=via_staff_invitation,
                now=now,
            )
        )
    except BookingRuleError as err:
        raise _RULE_ERRORS[err.code](err.message, code=err.code) from err

    # 2) Chemin rapide : message clair si l'utilisateur a déjà un billet
    if ticket_repository.find_active_for_user(db, user.id, event.id):
        raise ConflictError(
            "Vous avez déjà un billet pour cet événement.", code="ALREADY_HAS_TICKET"
        )

    # 3) Transaction atomique : décrément du stock + création du billet.
    #    En cas d'échec à n'importe quelle étape, ROLLBACK => le stock est restauré.
    try:
        if not ticket_repository.reserve_seat(db, category.id):
            db.rollback()
            raise ConflictError(
                f"Plus aucune place en catégorie « {category.label} ».", code="SOLD_OUT"
            )
        ticket = ticket_repository.add(
            db,
            Ticket(
                event_id=event.id,
                category_id=category.id,
                user_id=user.id,
                status=TicketStatus.VALIDE,
                price_paid=category.price,
            ),
        )
        db.commit()
    except IntegrityError as exc:
        # Deux requêtes simultanées du même utilisateur : l'index unique partiel
        # (user_id, event_id) WHERE status <> 'ANNULE' bloque la seconde.
        db.rollback()
        raise ConflictError(
            "Vous avez déjà un billet pour cet événement.", code="ALREADY_HAS_TICKET"
        ) from exc

    return ticket_repository.get_with_relations(db, ticket.id)


def invite_staff(db: Session, organizer: User, event_id: int, email: str) -> Ticket:
    event = event_repository.get(db, event_id)
    if event is None:
        raise NotFoundError("Événement introuvable.")
    if event.organizer_id != organizer.id:
        raise ForbiddenError("Vous n'êtes pas l'organisateur de cet événement.")
    staff_category = next((c for c in event.categories if c.type == CategoryType.STAFF), None)
    if staff_category is None:
        raise UnprocessableError(
            "Cet événement n'a pas de catégorie Staff.", code="NO_STAFF_CATEGORY"
        )
    member = user_repository.get_by_email(db, email)
    if member is None or member.role != UserRole.PARTICIPANT:
        raise NotFoundError("Aucun compte participant avec cet email.", code="USER_NOT_FOUND")
    return book(db, member, event_id, staff_category.id, via_staff_invitation=True)


def cancel(db: Session, user: User, ticket_id: int, now: datetime | None = None) -> Ticket:
    now = now or utcnow()
    ticket = _get_owned_ticket(db, user, ticket_id)
    if not can_transition(ticket.status, TicketStatus.ANNULE):
        raise ConflictError(
            f"Impossible d'annuler un billet {ticket.status.value}.", code="ILLEGAL_TRANSITION"
        )
    if not can_cancel(ticket.event.starts_at, now):
        raise ConflictError("L'événement a déjà commencé.", code="EVENT_STARTED")

    if not ticket_repository.mark_cancelled(db, ticket.id, now=now):
        db.rollback()
        raise ConflictError("Le billet vient d'être utilisé ou annulé.", code="ILLEGAL_TRANSITION")
    ticket_repository.release_seat(db, ticket.category_id)
    db.commit()
    return ticket_repository.get_with_relations(db, ticket.id)


def list_mine(db: Session, user: User) -> list[Ticket]:
    return ticket_repository.list_for_user(db, user.id)


def get_mine(db: Session, user: User, ticket_id: int) -> Ticket:
    return _get_owned_ticket(db, user, ticket_id)


def _get_owned_ticket(db: Session, user: User, ticket_id: int) -> Ticket:
    ticket = ticket_repository.get_with_relations(db, ticket_id)
    # 404 (et pas 403) : on ne révèle pas l'existence des billets des autres
    if ticket is None or ticket.user_id != user.id:
        raise NotFoundError("Billet introuvable.")
    return ticket


def to_out(ticket: Ticket, include_qr: bool = True) -> TicketOut:
    qr = None
    if include_qr and ticket.status == TicketStatus.VALIDE:
        qr = sign_ticket(ticket.code, ticket.event_id, get_settings().qr_secret)
    return TicketOut(
        id=ticket.id,
        code=ticket.code,
        status=ticket.status,
        price_paid=ticket.price_paid,
        created_at=ticket.created_at,
        used_at=ticket.used_at,
        holder_name=ticket.user.full_name,
        event=TicketEventOut.model_validate(ticket.event),
        category=TicketCategoryOut.model_validate(ticket.category),
        qr_token=qr,
    )
