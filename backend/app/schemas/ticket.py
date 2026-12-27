from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field

from app.domain.enums import CategoryType, ScanResult, TicketStatus
from app.schemas.common import ORMModel, UTCDateTime


class BookIn(BaseModel):
    category_id: int


class StaffInviteIn(BaseModel):
    email: EmailStr


class TicketEventOut(ORMModel):
    id: int
    title: str
    location_name: str
    starts_at: UTCDateTime
    ends_at: UTCDateTime


class TicketCategoryOut(ORMModel):
    id: int
    type: CategoryType
    label: str


class TicketOut(BaseModel):
    id: int
    code: str
    status: TicketStatus
    price_paid: Decimal
    created_at: UTCDateTime
    used_at: UTCDateTime | None
    holder_name: str
    event: TicketEventOut
    category: TicketCategoryOut
    qr_token: str | None = Field(
        default=None, description="Jeton HMAC à encoder dans le QR (présent si VALIDE)"
    )


class ScanIn(BaseModel):
    token: str = Field(min_length=10, max_length=512)


class ScanOut(BaseModel):
    result: ScanResult
    message: str
    holder_name: str
    category_label: str
    used_at: UTCDateTime
