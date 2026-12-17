"""HTTP middleware for correlation IDs, request body limits, and security headers."""

import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from app.core.config import Settings
from app.core.logging import correlation_id_ctx


class SecurityAndCorrelationMiddleware(BaseHTTPMiddleware):
    """Attach correlation IDs, enforce request size limits, and set security headers."""

    def __init__(self, app, settings: Settings) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._settings = settings

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming_id = request.headers.get("X-Correlation-ID", "").strip()
        corr_id = incoming_id[:64] if incoming_id else str(uuid.uuid4())
        token = correlation_id_ctx.set(corr_id)

        try:
            content_length = request.headers.get("content-length")
            if content_length is not None:
                try:
                    size = int(content_length)
                except ValueError:
                    return JSONResponse(
                        status_code=400,
                        content={
                            "error": {
                                "code": "INVALID_CONTENT_LENGTH",
                                "message": "Invalid Content-Length header.",
                                "correlation_id": corr_id,
                            }
                        },
                    )
                if size > self._settings.max_request_body_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "error": {
                                "code": "PAYLOAD_TOO_LARGE",
                                "message": "Request body exceeds maximum allowed size.",
                                "correlation_id": corr_id,
                            }
                        },
                    )

            response = await call_next(request)
            response.headers["X-Correlation-ID"] = corr_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["Permissions-Policy"] = (
                "camera=(), microphone=(), geolocation=(), payment=()"
            )
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )
            if request.url.path == "/docs":
                response.headers["Content-Security-Policy"] = (
                    "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; "
                    "script-src https://cdn.jsdelivr.net 'unsafe-inline'; "
                    "style-src https://cdn.jsdelivr.net 'unsafe-inline'; "
                    "img-src data: https://fastapi.tiangolo.com; connect-src 'self'"
                )
            if self._settings.environment in ("staging", "production"):
                response.headers["Strict-Transport-Security"] = (
                    "max-age=63072000; includeSubDomains; preload"
                )
            if request.url.path.startswith(self._settings.api_v1_prefix) and not (
                request.url.path.startswith(f"{self._settings.api_v1_prefix}/public")
                or request.url.path.startswith(f"{self._settings.api_v1_prefix}/health")
            ):
                response.headers["Cache-Control"] = "no-store, private"
            return response
        finally:
            correlation_id_ctx.reset(token)
