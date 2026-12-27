from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories import user_repository
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut

# Hash factice : on vérifie quand même un mot de passe si l'email n'existe pas,
# pour que le temps de réponse ne révèle pas quels emails sont inscrits.
_DUMMY_HASH = hash_password("dummy-password-1")


def register(db: Session, data: RegisterIn) -> TokenOut:
    email = data.email.lower().strip()
    if user_repository.get_by_email(db, email):
        raise ConflictError("Un compte existe déjà avec cet email.", code="EMAIL_TAKEN")
    user = User(
        email=email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role,
    )
    try:
        user_repository.add(db, user)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Un compte existe déjà avec cet email.", code="EMAIL_TAKEN") from exc
    return _token_for(user)


def authenticate(db: Session, data: LoginIn) -> TokenOut:
    user = user_repository.get_by_email(db, data.email)
    if user is None:
        verify_password(data.password, _DUMMY_HASH)
        raise UnauthorizedError("Email ou mot de passe incorrect.", code="BAD_CREDENTIALS")
    if not verify_password(data.password, user.password_hash):
        raise UnauthorizedError("Email ou mot de passe incorrect.", code="BAD_CREDENTIALS")
    return _token_for(user)


def _token_for(user: User) -> TokenOut:
    token, expires_in = create_access_token(user.id, user.role.value)
    return TokenOut(access_token=token, expires_in=expires_in, user=UserOut.model_validate(user))
