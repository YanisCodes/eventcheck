"""Règles métier de réservation (logique pure, testable sans BDD).

Le verrou anti-surbooking lui-même est fait en SQL (voir TicketRepository) :
ces fonctions valident tout ce qui peut l'être AVANT d'ouvrir la transaction.
"""

from dataclasses import dataclass
from datetime import datetime

from app.domain.enums import CategoryType
from app.domain.time_utils import ensure_utc

STUDENT_EMAIL_SUFFIXES = (
    ".edu.dz",
    "estin.dz",
    "esi.dz",
    "usthb.dz",
    "ensia.edu.dz",
    "univ-bejaia.dz",
    "ummto.dz",
)


class BookingRuleError(Exception):
    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass(frozen=True)
class BookingContext:
    category_type: CategoryType
    event_starts_at: datetime
    event_published: bool
    user_email: str
    via_staff_invitation: bool
    now: datetime


def is_student_email(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].lower().strip()
    if domain.startswith("univ-") and domain.endswith(".dz"):
        return True
    # "estin.dz" ou un sous-domaine "etu.estin.dz", mais PAS "notestin.dz"
    for suffix in STUDENT_EMAIL_SUFFIXES:
        base = suffix.lstrip(".")
        if domain == base or domain.endswith("." + base):
            return True
    return False


def check_booking_allowed(ctx: BookingContext) -> None:
    if not ctx.event_published:
        raise BookingRuleError("Cet événement n'est pas ouvert aux réservations.", "NOT_PUBLISHED")
    if ensure_utc(ctx.event_starts_at) <= ensure_utc(ctx.now):
        raise BookingRuleError("Cet événement a déjà commencé.", "EVENT_STARTED")
    if ctx.category_type == CategoryType.STAFF and not ctx.via_staff_invitation:
        raise BookingRuleError(
            "Les billets Staff sont attribués uniquement par l'organisateur.", "STAFF_ONLY"
        )
    if (
        ctx.category_type == CategoryType.ETUDIANT
        and not ctx.via_staff_invitation
        and not is_student_email(ctx.user_email)
    ):
        raise BookingRuleError(
            "Le tarif Étudiant exige un email universitaire (ex. @estin.dz, @univ-xxx.dz).",
            "STUDENT_EMAIL_REQUIRED",
        )


def can_cancel(event_starts_at: datetime, now: datetime) -> bool:
    return ensure_utc(now) < ensure_utc(event_starts_at)


def remaining(quota: int, sold: int) -> int:
    return max(quota - sold, 0)
