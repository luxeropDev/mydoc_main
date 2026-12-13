from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import auth, mydoc, protocols, smart_visit
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger, setup_logging
from app.core.security import validate_security_config
from app.integrations.mydoc_client import get_mydoc_client

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("MyDoc BFF Gateway starting")
    yield
    client = get_mydoc_client()
    await client.close()
    logger.info("MyDoc BFF Gateway stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    validate_security_config(settings)
    app = FastAPI(
        title="MyDoc — Connected Care BFF API",
        version="1.0.0",
        description="Тонкий серверный шлюз для мобильного приложения MyDoc (MedTech Hackathon 2026).",
        lifespan=lifespan,
    )

    origins = settings.cors_origins_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=(origins != ["*"]),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "ok": False,
                "code": exc.code,
                "message": exc.message,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first_err = exc.errors()[0] if exc.errors() else {}
        msg = first_err.get("msg", "Проверьте корректность введённых данных.")
        if msg.startswith("Value error, "):
            msg = msg.replace("Value error, ", "", 1)
        return JSONResponse(
            status_code=422,
            content={
                "ok": False,
                "code": "VALIDATION_ERROR",
                "message": msg,
                "details": [
                    {"field": ".".join(str(x) for x in e.get("loc", [])), "msg": e.get("msg")}
                    for e in exc.errors()
                ],
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception")
        return JSONResponse(
            status_code=500,
            content={
                "ok": False,
                "code": "INTERNAL_ERROR",
                "message": "Внутренняя ошибка сервера. Повторите попытку позже.",
            },
        )

    @app.get("/health", tags=["System"])
    async def health() -> dict:
        s = get_settings()
        return {
            "status": "ok",
            "service": "mydoc-connected-care-bff",
            "mydoc_configured": s.has_mydoc_token,
            "rate_limit_interval_sec": s.mydoc_rate_limit_interval_sec,
            "demo_auth_enabled": s.demo_auth_enabled,
        }

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(mydoc.router, prefix="/api/v1")
    app.include_router(smart_visit.router, prefix="/api/v1")
    app.include_router(protocols.router, prefix="/api/v1")

    return app


app = create_app()
