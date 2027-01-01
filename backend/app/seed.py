"""Peuple la base avec un jeu de données de démonstration réaliste.

Usage :
    python -m app.seed           # ne fait rien si les comptes démo existent déjà
    python -m app.seed --reset   # vide toutes les tables puis recrée les données

Les dates sont relatives à "maintenant" : la démo fonctionne quel que soit le jour.
"""

import argparse
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.domain.enums import CategoryType, TicketStatus, UserRole
from app.domain.time_utils import utcnow
from app.models import Event, Ticket, TicketCategory, User, WeatherCache
from app.repositories import user_repository
from app.services import booking_service

DEMO_PASSWORD = "Demo1234!"
TZ = ZoneInfo("Africa/Algiers")

ORGANIZERS = [
    ("orga@eventcheck.dz", "Club Scientifique ESTIN"),
    ("gdg@eventcheck.dz", "GDG Béjaïa"),
]
PARTICIPANTS = [
    ("participant@estin.dz", "Amine Benali"),
    ("visiteur@gmail.com", "Sara Hamidi"),
    ("staff@estin.dz", "Karim Ouali"),
    ("lina.meziane@estin.dz", "Lina Meziane"),
    ("yacine.boudiaf@univ-bejaia.dz", "Yacine Boudiaf"),
    ("nour.haddad@usthb.dz", "Nour Haddad"),
    ("rayan.saidi@gmail.com", "Rayan Saïdi"),
    ("ines.kaci@estin.dz", "Inès Kaci"),
    ("mehdi.larbi@esi.dz", "Mehdi Larbi"),
    ("salma.cherif@gmail.com", "Salma Chérif"),
    ("anis.touati@estin.dz", "Anis Touati"),
    ("meriem.aitali@ummto.dz", "Meriem Aït Ali"),
]


def local(days: int, hour: int, minute: int = 0) -> datetime:
    """Date locale (Algérie) à J+days, convertie en UTC."""
    base = datetime.now(TZ).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return (base + timedelta(days=days)).astimezone(ZoneInfo("UTC"))


def reset(db: Session) -> None:
    for model in (Ticket, TicketCategory, Event, WeatherCache, User):
        db.execute(delete(model))
    db.commit()


def make_users(db: Session) -> dict[str, User]:
    password_hash = hash_password(DEMO_PASSWORD)  # un seul hash : seed rapide
    users: dict[str, User] = {}
    for email, name in ORGANIZERS:
        users[email] = User(
            email=email, full_name=name, password_hash=password_hash, role=UserRole.ORGANIZER
        )
    for email, name in PARTICIPANTS:
        users[email] = User(
            email=email, full_name=name, password_hash=password_hash, role=UserRole.PARTICIPANT
        )
    db.add_all(users.values())
    db.commit()
    return users


def make_event(db: Session, organizer: User, categories: list[tuple], **fields) -> Event:
    event = Event(
        organizer_id=organizer.id,
        categories=[
            TicketCategory(type=t, label=label, price=Decimal(price), quota=quota, sold=0)
            for t, label, price, quota in categories
        ],
        **fields,
    )
    db.add(event)
    db.commit()
    return event


def cat(event: Event, type_: CategoryType) -> TicketCategory:
    return next(c for c in event.categories if c.type == type_)


def book(db: Session, user: User, event: Event, type_: CategoryType, staff=False) -> Ticket:
    return booking_service.book(
        db, user, event.id, cat(event, type_).id, via_staff_invitation=staff
    )


def seed(db: Session) -> None:
    u = make_users(db)
    club, gdg = u["orga@eventcheck.dz"], u["gdg@eventcheck.dz"]
    students = [
        u[e] for e, _ in PARTICIPANTS if not e.endswith("gmail.com") and e != "staff@estin.dz"
    ]
    externals = [u[e] for e, _ in PARTICIPANTS if e.endswith("gmail.com")]

    # 1) Aujourd'hui, dans 1h : démo du scanner à l'entrée
    ctf = make_event(
        db,
        club,
        [
            (CategoryType.STANDARD, "Standard", "300", 30),
            (CategoryType.ETUDIANT, "Étudiant", "0", 40),
            (CategoryType.STAFF, "Staff", "0", 8),
        ],
        title="Atelier CTF — Initiation au hacking éthique",
        description=(
            "Découverte des challenges Web, Crypto et Forensics. Apportez votre laptop "
            "avec une VM Kali ou Parrot. Encadré par l'équipe ZeroUno."
        ),
        location_name="ESTIN — Amphi A, Amizour",
        latitude=36.6406,
        longitude=4.9067,
        is_outdoor=False,
        is_published=True,
        starts_at=utcnow() + timedelta(hours=1),
        ends_at=utcnow() + timedelta(hours=4),
    )
    for s in students[:7]:
        book(db, s, ctf, CategoryType.ETUDIANT)
    for e in externals[:2]:
        book(db, e, ctf, CategoryType.STANDARD)
    book(db, u["staff@estin.dz"], ctf, CategoryType.STAFF, staff=True)

    # 2) Dans 3 jours, en extérieur : la météo Open-Meteo s'affiche
    astro = make_event(
        db,
        club,
        [
            (CategoryType.STANDARD, "Standard", "200", 25),
            (CategoryType.ETUDIANT, "Étudiant", "100", 25),
        ],
        title="Nuit des étoiles — Observation au Cap Carbon",
        description=(
            "Soirée d'observation avec télescopes du club d'astronomie. "
            "Prévoir une veste chaude. Annulation possible en cas de mauvais temps."
        ),
        location_name="Cap Carbon, Béjaïa",
        latitude=36.7756,
        longitude=5.1036,
        is_outdoor=True,
        is_published=True,
        starts_at=local(3, 20),
        ends_at=local(3, 23, 30),
    )
    for s in students[3:6]:
        book(db, s, astro, CategoryType.ETUDIANT)

    # 3) Dans 5 jours : catégorie Standard presque complète (démo "Complet")
    devops = make_event(
        db,
        gdg,
        [
            (CategoryType.STANDARD, "Standard", "500", 3),
            (CategoryType.ETUDIANT, "Étudiant", "0", 50),
        ],
        title="DevFest Béjaïa — DevOps, Cloud & CI/CD",
        description=(
            "Talks sur GitHub Actions, Docker et le déploiement gratuit "
            "(Render, Vercel, Neon). Networking et goodies."
        ),
        location_name="Université A. Mira — Campus Targa Ouzemmour",
        latitude=36.7509,
        longitude=5.0421,
        is_outdoor=False,
        is_published=True,
        starts_at=local(5, 9),
        ends_at=local(5, 17),
    )
    book(db, externals[0], devops, CategoryType.STANDARD)
    book(db, externals[1], devops, CategoryType.STANDARD)
    for s in students[:4]:
        book(db, s, devops, CategoryType.ETUDIANT)

    # 4) Dans 12 jours : hackathon (hors fenêtre météo)
    make_event(
        db,
        club,
        [
            (CategoryType.STANDARD, "Standard", "1000", 20),
            (CategoryType.ETUDIANT, "Étudiant", "500", 60),
            (CategoryType.STAFF, "Staff", "0", 10),
        ],
        title="Hackathon 24h — IA au service de l'Algérie",
        description="Équipes de 3 à 5. Thèmes : agriculture, santé, transport. Repas offerts.",
        location_name="ESTIN — Hall principal, Amizour",
        latitude=36.6406,
        longitude=4.9067,
        is_outdoor=False,
        is_published=True,
        starts_at=local(12, 9),
        ends_at=local(13, 9),
    )

    # 5) Brouillon (visible seulement par l'organisateur)
    make_event(
        db,
        gdg,
        [(CategoryType.STANDARD, "Standard", "0", 100)],
        title="Randonnée tech — Gouraya (brouillon)",
        description="Événement en préparation.",
        location_name="Parc national de Gouraya, Béjaïa",
        latitude=36.7631,
        longitude=5.0844,
        is_outdoor=True,
        is_published=False,
        starts_at=local(20, 8),
        ends_at=local(20, 14),
    )

    # 6) Événement passé avec billets déjà scannés (historique / stats)
    past = make_event(
        db,
        club,
        [
            (CategoryType.STANDARD, "Standard", "0", 50),
            (CategoryType.ETUDIANT, "Étudiant", "0", 50),
        ],
        title="Journée Portes Ouvertes — Clubs ESTIN",
        description="Présentation des clubs scientifiques de l'école.",
        location_name="ESTIN, Amizour",
        latitude=36.6406,
        longitude=4.9067,
        is_outdoor=True,
        is_published=True,
        starts_at=local(-20, 9),
        ends_at=local(-20, 16),
    )
    student_cat = cat(past, CategoryType.ETUDIANT)
    for i, s in enumerate(students):
        used = i < len(students) - 2
        db.add(
            Ticket(
                event_id=past.id,
                category_id=student_cat.id,
                user_id=s.id,
                status=TicketStatus.UTILISE if used else TicketStatus.VALIDE,
                price_paid=Decimal("0"),
                created_at=local(-25, 10),
                used_at=local(-20, 9, 10 + i * 3) if used else None,
                scanned_by_id=club.id if used else None,
            )
        )
    student_cat.sold = len(students)
    db.commit()

    # Un billet déjà utilisé sur l'atelier du jour (démo de l'alerte "Déjà scanné")
    demo_ticket = booking_service.list_mine(db, u["lina.meziane@estin.dz"])
    for t in demo_ticket:
        if t.event_id == ctf.id:
            t.status = TicketStatus.UTILISE
            t.used_at = utcnow() - timedelta(minutes=5)
            t.scanned_by_id = club.id
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed EventCheck")
    parser.add_argument("--reset", action="store_true", help="vider la base avant le seed")
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reset:
            reset(db)
            print("Base vidée.")
        elif user_repository.get_by_email(db, ORGANIZERS[0][0]):
            print("Données de démo déjà présentes (utilisez --reset pour recommencer).")
            return
        seed(db)
    print("Seed terminé ✅")
    print(f"  Organisateur : orga@eventcheck.dz / {DEMO_PASSWORD}")
    print(f"  Participant  : participant@estin.dz / {DEMO_PASSWORD} (email étudiant)")
    print(f"  Participant  : visiteur@gmail.com / {DEMO_PASSWORD} (non étudiant)")


if __name__ == "__main__":
    main()
