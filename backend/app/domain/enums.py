from enum import StrEnum


class UserRole(StrEnum):
    ORGANIZER = "ORGANIZER"
    PARTICIPANT = "PARTICIPANT"


class CategoryType(StrEnum):
    STANDARD = "STANDARD"
    ETUDIANT = "ETUDIANT"
    STAFF = "STAFF"


class TicketStatus(StrEnum):
    VALIDE = "VALIDE"
    UTILISE = "UTILISE"
    ANNULE = "ANNULE"


class ScanResult(StrEnum):
    OK = "OK"
    ALREADY_USED = "ALREADY_USED"
    CANCELLED = "CANCELLED"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    WRONG_EVENT = "WRONG_EVENT"
    UNKNOWN_TICKET = "UNKNOWN_TICKET"
