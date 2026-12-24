from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import CategoryType
from app.domain.time_utils import utcnow
from app.models.user import User


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (CheckConstraint("ends_at > starts_at", name="ck_event_dates"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organizer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    location_name: Mapped[str] = mapped_column(String(150))
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_outdoor: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    organizer: Mapped[User] = relationship()
    categories: Mapped[list["TicketCategory"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
        order_by="TicketCategory.id",
    )


class TicketCategory(Base):
    """Catégorie de billets d'un événement, avec son stock.

    La contrainte ck_category_stock garantit au niveau BDD qu'on ne dépasse
    JAMAIS le quota, même en cas de bug applicatif (défense en profondeur).
    """

    __tablename__ = "ticket_categories"
    __table_args__ = (
        UniqueConstraint("event_id", "type", name="uq_category_event_type"),
        CheckConstraint("quota >= 0", name="ck_category_quota_positive"),
        CheckConstraint("sold >= 0 AND sold <= quota", name="ck_category_stock"),
        CheckConstraint("price >= 0", name="ck_category_price_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    type: Mapped[CategoryType] = mapped_column(
        SAEnum(
            CategoryType, native_enum=False, length=20, name="category_type", create_constraint=True
        )
    )
    label: Mapped[str] = mapped_column(String(60))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    quota: Mapped[int] = mapped_column(Integer)
    sold: Mapped[int] = mapped_column(Integer, default=0)

    event: Mapped[Event] = relationship(back_populates="categories")
