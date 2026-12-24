from datetime import UTC, datetime, timedelta

import pytest

from app.domain.booking_rules import (
    BookingContext,
    BookingRuleError,
    can_cancel,
    check_booking_allowed,
    is_student_email,
    remaining,
)
from app.domain.enums import CategoryType

NOW = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)


def ctx(**overrides) -> BookingContext:
    base = {
        "category_type": CategoryType.STANDARD,
        "event_starts_at": NOW + timedelta(days=1),
        "event_published": True,
        "user_email": "amine@gmail.com",
        "via_staff_invitation": False,
        "now": NOW,
    }
    base.update(overrides)
    return BookingContext(**base)


def test_standard_booking_is_allowed():
    check_booking_allowed(ctx())  # ne lève pas


def test_staff_category_requires_invitation():
    with pytest.raises(BookingRuleError) as err:
        check_booking_allowed(ctx(category_type=CategoryType.STAFF))
    assert err.value.code == "STAFF_ONLY"
    check_booking_allowed(ctx(category_type=CategoryType.STAFF, via_staff_invitation=True))


def test_student_category_requires_university_email():
    with pytest.raises(BookingRuleError) as err:
        check_booking_allowed(ctx(category_type=CategoryType.ETUDIANT))
    assert err.value.code == "STUDENT_EMAIL_REQUIRED"
    check_booking_allowed(ctx(category_type=CategoryType.ETUDIANT, user_email="lina@estin.dz"))


def test_cannot_book_started_or_unpublished_event():
    with pytest.raises(BookingRuleError) as err:
        check_booking_allowed(ctx(event_starts_at=NOW - timedelta(minutes=1)))
    assert err.value.code == "EVENT_STARTED"
    with pytest.raises(BookingRuleError) as err:
        check_booking_allowed(ctx(event_published=False))
    assert err.value.code == "NOT_PUBLISHED"


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        ("a@estin.dz", True),
        ("a@univ-bejaia.dz", True),
        ("a@univ-tlemcen.dz", True),
        ("a@etu.usthb.dz", True),
        ("a@ensia.edu.dz", True),
        ("a@gmail.com", False),
        ("a@estin.dz.evil.com", False),
        ("a@notestin.dz", False),
    ],
)
def test_is_student_email(email, expected):
    assert is_student_email(email) is expected


def test_remaining_and_cancel_window():
    assert remaining(10, 3) == 7
    assert remaining(5, 5) == 0
    assert can_cancel(NOW + timedelta(hours=1), NOW)
    assert not can_cancel(NOW, NOW)
