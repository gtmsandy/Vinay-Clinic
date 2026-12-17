"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.security_headers import SecurityAndCorrelationMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the Vinay FastAPI modular monolith."""
    cfg = settings or get_settings()
    configure_logging(cfg.environment)

    docs_url = "/docs" if cfg.enable_api_docs else None
    redoc_url = None
    openapi_url = "/openapi.json" if cfg.enable_api_docs else None

    application = FastAPI(
        title=cfg.app_name,
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-ID", "Idempotency-Key"],
    )
    application.add_middleware(SecurityAndCorrelationMiddleware, settings=cfg)

    register_exception_handlers(application)
    application.include_router(api_v1_router, prefix=cfg.api_v1_prefix)
    return application


app = create_app()
