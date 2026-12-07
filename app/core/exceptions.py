"""Centralized application exceptions and handlers."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppException(Exception):
    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "app_error",
        details: Any = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found", details: Any = None) -> None:
        super().__init__(message, status_code=404, code="not_found", details=details)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Not authenticated", details: Any = None) -> None:
        super().__init__(message, status_code=401, code="unauthorized", details=details)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Insufficient permissions", details: Any = None) -> None:
        super().__init__(message, status_code=403, code="forbidden", details=details)


class ConflictError(AppException):
    def __init__(self, message: str = "Conflict", details: Any = None) -> None:
        super().__init__(message, status_code=409, code="conflict", details=details)


def error_body(
    *,
    message: str,
    code: str,
    status_code: int,
    details: Any = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "error": {
            "message": message,
            "code": code,
            "status_code": status_code,
            "details": details,
        },
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(
                message=exc.message,
                code=exc.code,
                status_code=exc.status_code,
                details=exc.details,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(
                message=str(exc.detail),
                code="http_error",
                status_code=exc.status_code,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_body(
                message="Validation failed",
                code="validation_error",
                status_code=422,
                details=exc.errors(),
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=error_body(
                message="Internal server error",
                code="internal_error",
                status_code=500,
                details=str(exc) if True else None,  # gated by debug in production later
            ),
        )
