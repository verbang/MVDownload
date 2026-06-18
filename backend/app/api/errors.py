# 统一错误模型

from enum import Enum
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class ErrorCode(str, Enum):
    """错误码枚举"""

    # 设置相关
    SETTINGS_MISSING_TMDB_TOKEN = "SETTINGS_MISSING_TMDB_TOKEN"
    SETTINGS_MISSING_115_COOKIE = "SETTINGS_MISSING_115_COOKIE"

    # TMDB 相关
    TMDB_UNAUTHORIZED = "TMDB_UNAUTHORIZED"
    TMDB_RATE_LIMITED = "TMDB_RATE_LIMITED"
    TMDB_NO_MATCH = "TMDB_NO_MATCH"
    TMDB_REQUEST_FAILED = "TMDB_REQUEST_FAILED"

    # BTDigg 相关
    BTDIGG_UNAVAILABLE = "BTDIGG_UNAVAILABLE"
    BTDIGG_PARSE_FAILED = "BTDIGG_PARSE_FAILED"

    # 资源相关
    RESOURCE_PARSE_FAILED = "RESOURCE_PARSE_FAILED"
    RESOURCE_INVALID_MAGNET = "RESOURCE_INVALID_MAGNET"

    # 115 相关
    COOKIE_MISSING = "115_COOKIE_MISSING"
    COOKIE_INVALID = "115_COOKIE_INVALID"
    ADD_TASK_FAILED = "115_ADD_TASK_FAILED"
    REFRESH_FAILED = "115_REFRESH_FAILED"

    # 数据库相关
    DATABASE_ERROR = "DATABASE_ERROR"

    # 通用
    UNKNOWN_ERROR = "UNKNOWN_ERROR"


class AppException(Exception):
    """应用业务异常"""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        detail: Any = None,
        status_code: int = 400,
    ):
        self.code = code
        self.message = message
        self.detail = detail
        self.status_code = status_code
        super().__init__(message)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """应用异常处理器"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code.value,
                "message": exc.message,
                "detail": str(exc.detail) if exc.detail else None,
            }
        },
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """通用异常处理器"""
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": ErrorCode.UNKNOWN_ERROR.value,
                "message": "服务器内部错误",
                "detail": None,
            }
        },
    )
