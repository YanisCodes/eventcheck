import csv
import io
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, UnprocessableError
from app.domain.time_utils import ensure_utc, utcnow
from app.models import Event, TicketCategory, User
from app.repositories import event_repository, ticket_repository
from app.schemas.event import (
    DEFAULT_LABELS,
    AttendeeOut,
    EventCreate,
    EventOut,
    EventStatsOut,
    EventUpdate,
)


def list_public(
    db: Session,
    *,
    search: str | None = None,
    include_past: bool = False,
    limit: int = 50,
    offset: int = 0,
    now: datetime | None = None,
) -> list[Event]:
    return event_repository.list_public(
        db,
        now=now or utcnow(),
        search=search,
        include_past=include_past,
        limit=limit,
        offset=offset,
    )


def get_public(db: Session, event_id: int, viewer: User | None = None) -> Event:
    event = event_repository.get(db, event_id)
    # Un brouillon n'est visible que par son organisateur
    if event is None or (
        not event.is_published and (viewer is None or viewer.id != event.organizer_id)
    ):
        raise NotFoundError("Événement introuvable.")
    return event


def get_owned(db: Session, event_id: int, organizer: User) -> Event:
    event = event_repository.get(db, event_id)
    if event is None:
        raise NotFoundError("Événement introuvable.")
    if event.organizer_id != organizer.id:
        raise ForbiddenError("Vous n'êtes pas l'organisateur de cet événement.")
    return event


def create(db: Session, organizer: User, data: EventCreate, now: datetime | None = None) -> Event:
    if ensure_utc(data.starts_at) <= (now or utcnow()):
        raise UnprocessableError("La date de début doit être dans le futur.", code="PAST_DATE")
    event = Event(
        organizer_id=organizer.id,
        title=data.title.strip(),
        description=data.description.strip(),
        location_name=data.location_name.strip(),
        latitude=data.latitude,
        longitude=data.longitude,
        is_outdoor=data.is_outdoor,
        is_published=data.is_published,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        categories=[
            TicketCategory(
                type=c.type,
                label=(c.label or DEFAULT_LABELS[c.type]).strip(),
                price=c.price,
                quota=c.quota,
                sold=0,
            )
            for c in data.categories
        ],
    )
    event_repository.add(db, event)
    db.commit()
    return event_repository.get(db, event.id)


def update(db: Session, organizer: User, event_id: int, data: EventUpdate) -> Event:
    event = get_owned(db, event_id, organizer)
    fields = data.model_dump(exclude_unset=True, exclude={"categories"})
    for key, value in fields.items():
        if value is not None:
            setattr(event, key, value.strip() if isinstance(value, str) else value)

    if ensure_utc(event.ends_at) <= ensure_utc(event.starts_at):
        db.rollback()
        raise UnprocessableError("La date de fin doit être après la date de début.")
    if event.is_outdoor and event.latitude is None:
        db.rollback()
        raise UnprocessableError("Un événement en extérieur doit être géolocalisé.")

    known = {c.id: c for c in event.categories}
    for patch in data.categories or []:
        category = known.get(patch.id)
        if category is None:
            db.rollback()
            raise NotFoundError(f"Catégorie {patch.id} introuvable pour cet événement.")
        if patch.price is not None:
            category.price = patch.price
        if patch.quota is not None:
            db.flush()
            if not event_repository.set_category_quota(db, category.id, event.id, patch.quota):
                db.rollback()
                raise ConflictError(
                    f"Quota impossible : déjà {category.sold} billet(s) vendus "
                    f"en « {category.label} ».",
                    code="QUOTA_BELOW_SOLD",
                )
    db.commit()
    db.expire_all()
    return event_repository.get(db, event.id)


def delete(db: Session, organizer: User, event_id: int) -> None:
    event = get_owned(db, event_id, organizer)
    if any(c.sold > 0 for c in event.categories):
        raise ConflictError(
            "Des billets ont déjà été réservés : dépubliez l'événement au lieu de le supprimer.",
            code="HAS_TICKETS",
        )
    event_repository.delete(db, event)
    db.commit()


def list_mine_with_stats(db: Session, organizer: User) -> list[EventStatsOut]:
    events = event_repository.list_by_organizer(db, organizer.id)
    scanned = event_repository.scanned_counts(db, [e.id for e in events])
    return [
        EventStatsOut(
            **EventOut.model_validate(e).model_dump(),
            total_quota=sum(c.quota for c in e.categories),
            total_sold=sum(c.sold for c in e.categories),
            total_scanned=scanned.get(e.id, 0),
        )
        for e in events
    ]


def attendees(db: Session, organizer: User, event_id: int) -> list[AttendeeOut]:
    get_owned(db, event_id, organizer)
    return [
        AttendeeOut(
            ticket_id=t.id,
            holder_name=t.user.full_name,
            holder_email=t.user.email,
            category_label=t.category.label,
            status=t.status.value,
            created_at=t.created_at,
            used_at=t.used_at,
        )
        for t in ticket_repository.list_for_event(db, event_id)
    ]


def attendees_csv(db: Session, organizer: User, event_id: int) -> tuple[str, str]:
    """Export CSV (séparateur ';' + BOM UTF-8 : s'ouvre correctement dans Excel)."""
    event = get_owned(db, event_id, organizer)
    rows = attendees(db, organizer, event_id)
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(["billet", "nom", "email", "categorie", "statut", "reserve_le", "entree_a"])
    for a in rows:
        writer.writerow(
            [
                a.ticket_id,
                _csv_safe(a.holder_name),
                _csv_safe(a.holder_email),
                a.category_label,
                a.status,
                a.created_at.isoformat(timespec="minutes"),
                a.used_at.isoformat(timespec="minutes") if a.used_at else "",
            ]
        )
    filename = f"participants-evenement-{event.id}.csv"
    return "\ufeff" + buffer.getvalue(), filename


def _csv_safe(value: str) -> str:
    """Neutralise l'injection de formules (=, +, -, @) à l'ouverture dans Excel."""
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value
