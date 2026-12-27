"""Requêtes sur les billets, dont les opérations ATOMIQUES anti-surbooking / anti-rejeu.

Principe : on ne fait jamais "lire le stock en Python, puis écrire". La condition
est dans la clause WHERE de l'UPDATE, que la BDD évalue sous verrou de ligne :

    UPDATE ticket_categories SET sold = sold + 1
    WHERE id = :id AND sold < quota
    RETURNING id;

Si deux requêtes visent la dernière place en même temps, PostgreSQL sérialise les
deux UPDATE sur la même ligne : la 2e réévalue `sold < quota` après le commit de la
1re, trouve 0 ligne, et la réservation est refusée.
"""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.domain.enums import TicketStatus
from app.models import Event, Ticket, TicketCategory


def reserve_seat(db: Session, category_id: int) -> bool:
    stmt = (
        update(TicketCategory)
        .where(TicketCategory.id == category_id, TicketCategory.sold < TicketCategory.quota)
        .values(sold=TicketCategory.sold + 1)
        .returning(TicketCategory.id)
        .execution_options(synchronize_session=False)
    )
    return db.execute(stmt).first() is not None


def release_seat(db: Session, category_id: int) -> None:
    stmt = (
        update(TicketCategory)
        .where(TicketCategory.id == category_id, TicketCategory.sold > 0)
        .values(sold=TicketCategory.sold - 1)
        .execution_options(synchronize_session=False)
    )
    db.execute(stmt)


def mark_used(db: Session, ticket_id: int, *, now: datetime, scanner_id: int) -> bool:
    """VALIDE -> UTILISE, uniquement si le billet est encore VALIDE (anti double-scan)."""
    stmt = (
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.status == TicketStatus.VALIDE)
        .values(status=TicketStatus.UTILISE, used_at=now, scanned_by_id=scanner_id)
        .returning(Ticket.id)
        .execution_options(synchronize_session=False)
    )
    return db.execute(stmt).first() is not None


def mark_cancelled(db: Session, ticket_id: int, *, now: datetime) -> bool:
    """VALIDE -> ANNULE, uniquement si le billet est encore VALIDE."""
    stmt = (
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.status == TicketStatus.VALIDE)
        .values(status=TicketStatus.ANNULE, cancelled_at=now)
        .returning(Ticket.id)
        .execution_options(synchronize_session=False)
    )
    return db.execute(stmt).first() is not None


def find_active_for_user(db: Session, user_id: int, event_id: int) -> Ticket | None:
    return db.scalar(
        select(Ticket).where(
            Ticket.user_id == user_id,
            Ticket.event_id == event_id,
            Ticket.status != TicketStatus.ANNULE,
        )
    )


def get_with_relations(db: Session, ticket_id: int) -> Ticket | None:
    return db.scalar(
        select(Ticket)
        .options(
            joinedload(Ticket.event).joinedload(Event.organizer),
            joinedload(Ticket.category),
            joinedload(Ticket.user),
        )
        .where(Ticket.id == ticket_id)
        .execution_options(populate_existing=True)
    )


def get_by_code(db: Session, code: str) -> Ticket | None:
    return db.scalar(
        select(Ticket)
        .options(joinedload(Ticket.category), joinedload(Ticket.user))
        .where(Ticket.code == code)
        .execution_options(populate_existing=True)
    )


def list_for_user(db: Session, user_id: int) -> list[Ticket]:
    stmt = (
        select(Ticket)
        .options(
            joinedload(Ticket.event).joinedload(Event.organizer),
            joinedload(Ticket.category),
            joinedload(Ticket.user),
        )
        .join(Ticket.event)
        .where(Ticket.user_id == user_id)
        .order_by(Event.starts_at.desc())
    )
    return list(db.scalars(stmt).unique())


def list_for_event(db: Session, event_id: int) -> list[Ticket]:
    stmt = (
        select(Ticket)
        .options(joinedload(Ticket.user), joinedload(Ticket.category))
        .where(Ticket.event_id == event_id)
        .order_by(Ticket.created_at.asc())
    )
    return list(db.scalars(stmt).unique())


def add(db: Session, ticket: Ticket) -> Ticket:
    db.add(ticket)
    db.flush()
    return ticket
