"""Exceptions métier, traduites en réponses HTTP par les handlers de main.py.

Les services lèvent ces exceptions : ils ne connaissent pas FastAPI.
"""


class DomainError(Exception):
    status_code = 400
    code = "BAD_REQUEST"

    def __init__(
        self,
        message: str,
        code: str | None = None,
        extra: dict | None = None,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        self.extra = extra or {}
        self.headers = headers


class NotFoundError(DomainError):
    status_code = 404
    code = "NOT_FOUND"


class ForbiddenError(DomainError):
    status_code = 403
    code = "FORBIDDEN"


class ConflictError(DomainError):
    status_code = 409
    code = "CONFLICT"


class UnprocessableError(DomainError):
    status_code = 422
    code = "UNPROCESSABLE"


class UnauthorizedError(DomainError):
    status_code = 401
    code = "UNAUTHORIZED"


class TooManyRequestsError(DomainError):
    status_code = 429
    code = "RATE_LIMITED"
