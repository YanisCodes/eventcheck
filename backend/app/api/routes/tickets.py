from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_participant
from app.core.database import get_db
from app.models import User
from app.schemas.ticket import TicketOut
from app.services import booking_service

router = APIRouter(prefix="/tickets", tags=["Billets"])


@router.get("/me", response_model=list[TicketOut])
def my_tickets(db: Session = Depends(get_db), user: User = Depends(require_participant)):
    return [booking_service.to_out(t) for t in booking_service.list_mine(db, user)]


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int, db: Session = Depends(get_db), user: User = Depends(require_participant)
):
    return booking_service.to_out(booking_service.get_mine(db, user, ticket_id))


@router.post("/{ticket_id}/cancel", response_model=TicketOut)
def cancel_ticket(
    ticket_id: int, db: Session = Depends(get_db), user: User = Depends(require_participant)
):
    return booking_service.to_out(booking_service.cancel(db, user, ticket_id))
