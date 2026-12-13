import re
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import ai, auth, mydoc, protocols, records, smart_visit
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
        docs_url="/docs" if settings.docs_effective else None,
        redoc_url="/redoc" if settings.docs_effective else None,
        openapi_url="/openapi.json" if settings.docs_effective else None,
    )

    _rid_ok = re.compile(r"^[A-Za-z0-9\-_.]{8,64}$")

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        incoming = request.headers.get("x-request-id", "")
        rid = incoming if _rid_ok.match(incoming) else uuid.uuid4().hex
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    origins = settings.cors_origins_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=(origins != ["*"]),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept", "Idempotency-Key"],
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
            "demo_auth_enabled": s.demo_auth_effective,
            "env": s.normalized_env,
            "ai_enabled": s.ai_enabled,
            "green_api_configured": s.green_api_configured,
        }

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(mydoc.router, prefix="/api/v1")
    app.include_router(smart_visit.router, prefix="/api/v1")
    app.include_router(protocols.router, prefix="/api/v1")
    app.include_router(records.router, prefix="/api/v1")
    app.include_router(ai.router, prefix="/api/v1")

    return app


app = create_app()
