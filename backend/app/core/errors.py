"""Consistent API error envelope and safe exception handlers."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import correlation_id_ctx, get_logger

logger = get_logger("vinay.errors")


class AppError(Exception):
    """Domain or security exception mapped to a stable error code without internal leaks."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _error_payload(code: str, message: str) -> dict[str, dict[str, str]]:
    return {
        "error": {
            "code": code,
            "message": message,
            "correlation_id": correlation_id_ctx.get("-"),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register safe exception handlers that never leak tracebacks or SQL details."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_request: Request, exc: HTTPException) -> JSONResponse:
        code = f"HTTP_{exc.status_code}"
        detail = exc.detail if isinstance(exc.detail, str) else "Request could not be completed."
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(code, detail),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Expose field locations safely without echoing raw sensitive values
        fields = [".".join(str(part) for part in err.get("loc", [])) for err in exc.errors()[:10]]
        msg = "Input validation failed."
        if fields:
            msg = f"Input validation failed for: {', '.join(fields)}"
        return JSONResponse(
            status_code=422,
            content=_error_payload("VALIDATION_ERROR", msg),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled_exception",
            path=request.url.path,
            method=request.method,
            exc_type=type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                "INTERNAL_ERROR",
                "An unexpected error occurred. Please try again later.",
            ),
        )
