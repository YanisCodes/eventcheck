"""Dépendances FastAPI : utilisateur courant et contrôle des rôles (RBAC)."""

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.domain.enums import UserRole
from app.models import User
from app.repositories import user_repository

bearer = HTTPBearer(auto_error=False, description="Jeton JWT obtenu via /auth/login")


def _user_from_credentials(
    credentials: HTTPAuthorizationCredentials | None, db: Session
) -> User | None:
    if credentials is None:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise UnauthorizedError("Session invalide ou expirée.", code="INVALID_TOKEN") from exc
    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("Session invalide ou expirée.", code="INVALID_TOKEN")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    user = _user_from_credentials(credentials, db)
    if user is None:
        raise UnauthorizedError("Authentification requise.", code="NOT_AUTHENTICATED")
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User | None:
    try:
        return _user_from_credentials(credentials, db)
    except UnauthorizedError:
        return None


def require_role(role: UserRole):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise ForbiddenError("Action réservée à un autre rôle.", code="WRONG_ROLE")
        return user

    return checker


require_organizer = require_role(UserRole.ORGANIZER)
require_participant = require_role(UserRole.PARTICIPANT)
