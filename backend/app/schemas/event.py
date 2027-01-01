from datetime import date
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, Field, computed_field, model_validator

from app.domain.booking_rules import remaining
from app.domain.enums import CategoryType
from app.schemas.common import ORMModel, UTCDateTime

DEFAULT_LABELS = {
    CategoryType.STANDARD: "Standard",
    CategoryType.ETUDIANT: "Étudiant",
    CategoryType.STAFF: "Staff",
}


class CategoryIn(BaseModel):
    type: CategoryType
    label: str | None = Field(default=None, max_length=60)
    price: Decimal = Field(default=Decimal("0"), ge=0, le=100000, decimal_places=2)
    quota: int = Field(ge=1, le=10000)


class CategoryPatch(BaseModel):
    id: int
    price: Decimal | None = Field(default=None, ge=0, le=100000, decimal_places=2)
    quota: int | None = Field(default=None, ge=0, le=10000)


class _EventFields(BaseModel):
    @model_validator(mode="after")
    def check_coherence(self):
        starts = getattr(self, "starts_at", None)
        ends = getattr(self, "ends_at", None)
        if starts and ends and ends <= starts:
            raise ValueError("La date de fin doit être après la date de début")
        lat, lon = getattr(self, "latitude", None), getattr(self, "longitude", None)
        if (lat is None) != (lon is None):
            raise ValueError("Latitude et longitude doivent être fournies ensemble")
        return self


class EventCreate(_EventFields):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(default="", max_length=5000)
    location_name: str = Field(min_length=2, max_length=150)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_outdoor: bool = False
    is_published: bool = True
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    categories: list[CategoryIn] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def check_categories(self):
        types = [c.type for c in self.categories]
        if len(types) != len(set(types)):
            raise ValueError(
                "Chaque catégorie (Standard, Étudiant, Staff) ne peut apparaître qu'une fois"
            )
        if self.is_outdoor and self.latitude is None:
            raise ValueError("Un événement en extérieur doit être géolocalisé (pour la météo)")
        return self


class EventUpdate(_EventFields):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    location_name: str | None = Field(default=None, min_length=2, max_length=150)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_outdoor: bool | None = None
    is_published: bool | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    categories: list[CategoryPatch] | None = None


class CategoryOut(ORMModel):
    id: int
    type: CategoryType
    label: str
    price: Decimal
    quota: int
    sold: int

    @computed_field
    @property
    def remaining(self) -> int:
        return remaining(self.quota, self.sold)


class OrganizerOut(ORMModel):
    id: int
    full_name: str


class EventOut(ORMModel):
    id: int
    title: str
    description: str
    location_name: str
    latitude: float | None
    longitude: float | None
    is_outdoor: bool
    is_published: bool
    starts_at: UTCDateTime
    ends_at: UTCDateTime
    organizer: OrganizerOut
    categories: list[CategoryOut]


class EventStatsOut(EventOut):
    total_quota: int
    total_sold: int
    total_scanned: int


class AttendeeOut(BaseModel):
    ticket_id: int
    holder_name: str
    holder_email: str
    category_label: str
    status: str
    created_at: UTCDateTime
    used_at: UTCDateTime | None


class ForecastOut(BaseModel):
    date: date
    label: str
    emoji: str
    temp_min: float | None
    temp_max: float | None
    precipitation_probability: int | None


class WeatherOut(BaseModel):
    available: bool
    reason: str | None = None
    message: str
    source: str | None = None
    forecast: ForecastOut | None = None
