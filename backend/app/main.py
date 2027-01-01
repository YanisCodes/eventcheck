import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, events, health, tickets
from app.core.config import get_settings
from app.core.errors import DomainError
from app.core.middleware import RequestContextMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("eventcheck")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "Billetterie & contrôle d'accès par QR Code signé (HMAC-SHA256) pour clubs "
            "étudiants. Cliquez sur **Authorize** et collez le `access_token` de /auth/login."
        ),
    )

    app.add_middleware(RequestContextMiddleware)

    # CORS strict : seulement le frontend déployé + localhost (cf. CORS_ORIGINS)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After", "Content-Disposition"],
    )

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code, **exc.extra},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        errors = [
            {
                "field": ".".join(str(p) for p in err["loc"] if p != "body"),
                "message": str(err["msg"]).removeprefix("Value error, "),
            }
            for err in exc.errors()
        ]
        first = errors[0]["message"] if errors else "Données invalides"
        return JSONResponse(
            status_code=422,
            content={"detail": first, "code": "VALIDATION_ERROR", "errors": errors},
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(_: Request, exc: Exception):
        logger.exception("Erreur inattendue", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Erreur interne du serveur.", "code": "INTERNAL_ERROR"},
        )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(tickets.router)
    return app


app = create_app()
