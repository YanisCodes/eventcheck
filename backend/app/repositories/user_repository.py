from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_email(db: Session, email: str) -> User | None:
    # Les emails sont toujours stockés en minuscules => l'index ix_users_email est utilisé
    return db.scalar(select(User).where(User.email == email.lower().strip()))


def add(db: Session, user: User) -> User:
    db.add(user)
    db.flush()
    return user
