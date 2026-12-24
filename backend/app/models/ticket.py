import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import TicketStatus
from app.domain.time_utils import utcnow
from app.models.event import Event, TicketCategory
from app.models.user import User


def _new_code() -> str:
    return uuid.uuid4().hex


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        # Unicité "1 billet actif par utilisateur et par événement" garantie par la BDD.
        # Index partiel : un billet ANNULE n'empêche pas de re-réserver.
        Index(
            "uq_ticket_user_event_active",
            "user_id",
            "event_id",
            unique=True,
            postgresql_where=text("status <> 'ANNULE'"),
            sqlite_where=text("status <> 'ANNULE'"),
        ),
        Index("ix_tickets_event_status", "event_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, default=_new_code)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("ticket_categories.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[TicketStatus] = mapped_column(
        SAEnum(
            TicketStatus,
            native_enum=False,
            length=20,
            name="ticket_status",
            create_constraint=True,
        ),
        default=TicketStatus.VALIDE,
    )
    price_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scanned_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    event: Mapped[Event] = relationship()
    category: Mapped[TicketCategory] = relationship()
    user: Mapped[User] = relationship(foreign_keys=[user_id])
