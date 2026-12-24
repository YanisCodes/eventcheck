from datetime import UTC, datetime
from zoneinfo import ZoneInfo


def utcnow() -> datetime:
    return datetime.now(UTC)


def ensure_utc(dt: datetime) -> datetime:
    """SQLite renvoie des datetimes naïfs : on les considère comme UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def format_local_hhmm(dt: datetime, tz_name: str = "Africa/Algiers") -> str:
    return ensure_utc(dt).astimezone(ZoneInfo(tz_name)).strftime("%H:%M")


def already_scanned_message(used_at: datetime, tz_name: str = "Africa/Algiers") -> str:
    return f"Déjà scanné à {format_local_hhmm(used_at, tz_name)}"
