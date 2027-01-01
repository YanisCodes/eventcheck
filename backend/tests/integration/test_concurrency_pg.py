"""Tests de concurrence RÉELLE (threads + PostgreSQL).

Ignorés sur SQLite ; exécutés en CI avec le service PostgreSQL de GitHub Actions.
Ils prouvent que le stock n'est jamais dépassé et qu'un billet ne peut être
scanné qu'une fois, même avec des requêtes strictement simultanées.
"""

import threading
from datetime import timedelta
from decimal import Decimal

import pytest

from app.core.database import SessionLocal
from app.core.errors import ConflictError
from app.domain.enums import CategoryType, TicketStatus, UserRole
from app.domain.time_utils import utcnow
from app.models import Event, Ticket, TicketCategory, User
from app.services import booking_service

pytestmark = pytest.mark.postgres


def _make_users(n: int) -> list[int]:
    with SessionLocal() as db:
        users = [
            User(
                email=f"user{i}@gmail.com",
                full_name=f"User {i}",
                password_hash="x",
                role=UserRole.PARTICIPANT if i else UserRole.ORGANIZER,
            )
            for i in range(n + 1)
        ]
        db.add_all(users)
        db.commit()
        return [u.id for u in users]


def _make_event(organizer_id: int, quota: int) -> tuple[int, int]:
    with SessionLocal() as db:
        event = Event(
            organizer_id=organizer_id,
            title="Concurrence",
            location_name="ESTIN",
            starts_at=utcnow() + timedelta(days=1),
            ends_at=utcnow() + timedelta(days=1, hours=2),
            categories=[
                TicketCategory(
                    type=CategoryType.STANDARD, label="Standard", price=Decimal(0), quota=quota
                )
            ],
        )
        db.add(event)
        db.commit()
        return event.id, event.categories[0].id


def _run_in_parallel(func, args_list):
    barrier = threading.Barrier(len(args_list))
    results = []
    lock = threading.Lock()

    def worker(args):
        barrier.wait()  # tous les threads partent en même temps
        outcome = func(*args)
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=worker, args=(a,)) for a in args_list]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def _try_book(user_id: int, event_id: int, category_id: int) -> str:
    with SessionLocal() as db:
        user = db.get(User, user_id)
        try:
            booking_service.book(db, user, event_id, category_id)
            return "OK"
        except ConflictError as err:
            return err.code


def test_no_overbooking_under_concurrent_load(db_schema):
    ids = _make_users(20)
    event_id, category_id = _make_event(ids[0], quota=5)

    results = _run_in_parallel(_try_book, [(uid, event_id, category_id) for uid in ids[1:]])

    assert results.count("OK") == 5
    assert results.count("SOLD_OUT") == 15
    with SessionLocal() as db:
        assert db.get(TicketCategory, category_id).sold == 5
        assert db.query(Ticket).filter_by(event_id=event_id).count() == 5


def test_same_user_spamming_book_gets_exactly_one_ticket(db_schema):
    ids = _make_users(1)
    event_id, category_id = _make_event(ids[0], quota=50)

    results = _run_in_parallel(_try_book, [(ids[1], event_id, category_id)] * 10)

    assert results.count("OK") == 1
    with SessionLocal() as db:
        assert db.get(TicketCategory, category_id).sold == 1  # stock restauré par ROLLBACK
        assert db.query(Ticket).filter_by(user_id=ids[1]).count() == 1


def test_double_scan_race_only_one_wins(db_schema):
    from app.repositories import ticket_repository

    ids = _make_users(1)
    event_id, category_id = _make_event(ids[0], quota=5)
    with SessionLocal() as db:
        ticket = booking_service.book(db, db.get(User, ids[1]), event_id, category_id)
        ticket_id = ticket.id

    def try_scan():
        with SessionLocal() as db:
            ok = ticket_repository.mark_used(db, ticket_id, now=utcnow(), scanner_id=ids[0])
            db.commit()
            return ok

    results = _run_in_parallel(try_scan, [()] * 8)
    assert results.count(True) == 1
    with SessionLocal() as db:
        assert db.get(Ticket, ticket_id).status == TicketStatus.UTILISE
