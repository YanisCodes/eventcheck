from datetime import datetime

from sqlalchemy import case, func, or_, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.domain.enums import TicketStatus
from app.models import Event, Ticket, TicketCategory


def get(db: Session, event_id: int) -> Event | None:
    return db.scalar(
        select(Event)
        .options(selectinload(Event.categories), joinedload(Event.organizer))
        .where(Event.id == event_id)
    )


def list_public(
    db: Session,
    *,
    now: datetime,
    search: str | None,
    include_past: bool,
    limit: int,
    offset: int,
) -> list[Event]:
    # selectinload/joinedload : 1 requête pour les événements + 1 pour toutes les
    # catégories (pas de N+1), organisateur joint dans la même requête.
    stmt = (
        select(Event)
        .options(selectinload(Event.categories), joinedload(Event.organizer))
        .where(Event.is_published.is_(True))
    )
    if not include_past:
        stmt = stmt.where(Event.ends_at >= now)
    if search:
        pattern = f"%{search.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Event.title).like(pattern), func.lower(Event.location_name).like(pattern)
            )
        )
    stmt = stmt.order_by(Event.starts_at.asc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).unique())


def list_by_organizer(db: Session, organizer_id: int) -> list[Event]:
    stmt = (
        select(Event)
        .options(selectinload(Event.categories), joinedload(Event.organizer))
        .where(Event.organizer_id == organizer_id)
        .order_by(Event.starts_at.desc())
    )
    return list(db.scalars(stmt).unique())


def scanned_counts(db: Session, event_ids: list[int]) -> dict[int, int]:
    """Nombre de billets scannés par événement, en UNE requête agrégée."""
    if not event_ids:
        return {}
    stmt = (
        select(
            Ticket.event_id,
            func.sum(case((Ticket.status == TicketStatus.UTILISE, 1), else_=0)),
        )
        .where(Ticket.event_id.in_(event_ids))
        .group_by(Ticket.event_id)
    )
    return {event_id: int(count or 0) for event_id, count in db.execute(stmt)}


def set_category_quota(db: Session, category_id: int, event_id: int, quota: int) -> bool:
    """Modifie le quota seulement s'il reste >= aux billets déjà vendus (atomique)."""
    stmt = (
        update(TicketCategory)
        .where(
            TicketCategory.id == category_id,
            TicketCategory.event_id == event_id,
            TicketCategory.sold <= quota,
        )
        .values(quota=quota)
        .returning(TicketCategory.id)
        .execution_options(synchronize_session=False)
    )
    return db.execute(stmt).first() is not None


def add(db: Session, event: Event) -> Event:
    db.add(event)
    db.flush()
    return event


def delete(db: Session, event: Event) -> None:
    db.delete(event)
