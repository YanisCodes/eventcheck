from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user, require_organizer, require_participant
from app.core.database import get_db
from app.models import User
from app.schemas.event import (
    AttendeeOut,
    EventCreate,
    EventOut,
    EventStatsOut,
    EventUpdate,
)
from app.schemas.ticket import BookIn, ScanIn, ScanOut, StaffInviteIn, TicketOut
from app.services import booking_service, event_service, scan_service

router = APIRouter(prefix="/events", tags=["Événements"])


@router.get("", response_model=list[EventOut])
def list_events(
    q: str | None = Query(default=None, max_length=100, description="Recherche titre / lieu"),
    include_past: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return event_service.list_public(
        db, search=q, include_past=include_past, limit=limit, offset=offset
    )


@router.get("/mine", response_model=list[EventStatsOut], tags=["Organisateur"])
def my_events(db: Session = Depends(get_db), user: User = Depends(require_organizer)):
    return event_service.list_mine_with_stats(db, user)


@router.post(
    "", response_model=EventOut, status_code=status.HTTP_201_CREATED, tags=["Organisateur"]
)
def create_event(
    data: EventCreate, db: Session = Depends(get_db), user: User = Depends(require_organizer)
):
    return event_service.create(db, user, data)


@router.get("/{event_id}", response_model=EventOut)
def get_event(
    event_id: int, db: Session = Depends(get_db), viewer: User | None = Depends(get_optional_user)
):
    return event_service.get_public(db, event_id, viewer)


@router.patch("/{event_id}", response_model=EventOut, tags=["Organisateur"])
def update_event(
    event_id: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
):
    return event_service.update(db, user, event_id, data)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Organisateur"])
def delete_event(
    event_id: int, db: Session = Depends(get_db), user: User = Depends(require_organizer)
):
    event_service.delete(db, user, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{event_id}/tickets",
    response_model=TicketOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Billets"],
)
def book_ticket(
    event_id: int,
    data: BookIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_participant),
):
    ticket = booking_service.book(db, user, event_id, data.category_id)
    return booking_service.to_out(ticket)


@router.post(
    "/{event_id}/staff-tickets",
    response_model=TicketOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Organisateur"],
)
def invite_staff(
    event_id: int,
    data: StaffInviteIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
):
    ticket = booking_service.invite_staff(db, user, event_id, data.email)
    # L'organisateur ne reçoit pas le QR : seul le titulaire peut l'afficher
    return booking_service.to_out(ticket, include_qr=False)


@router.get("/{event_id}/attendees", response_model=list[AttendeeOut], tags=["Organisateur"])
def attendees(
    event_id: int, db: Session = Depends(get_db), user: User = Depends(require_organizer)
):
    return event_service.attendees(db, user, event_id)


@router.get("/{event_id}/attendees.csv", tags=["Organisateur"])
def attendees_csv(
    event_id: int, db: Session = Depends(get_db), user: User = Depends(require_organizer)
):
    content, filename = event_service.attendees_csv(db, user, event_id)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{event_id}/scan", response_model=ScanOut, tags=["Contrôle d'accès"])
def scan_ticket(
    event_id: int,
    data: ScanIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
):
    return scan_service.scan(db, user, event_id, data.token)
