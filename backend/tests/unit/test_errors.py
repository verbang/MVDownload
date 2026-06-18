# 错误模型测试

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.errors import (
    AppException,
    ErrorCode,
    app_exception_handler,
    generic_exception_handler,
)


@pytest.fixture
def app():
    """创建测试应用"""
    test_app = FastAPI()
    test_app.add_exception_handler(AppException, app_exception_handler)
    test_app.add_exception_handler(Exception, generic_exception_handler)

    @test_app.get("/test-error")
    async def raise_app_error():
        raise AppException(
            code=ErrorCode.TMDB_UNAUTHORIZED,
            message="TMDB Token 无效",
            detail="Token 格式错误",
        )

    @test_app.get("/test-generic-error")
    async def raise_generic_error():
        raise ValueError("意外错误")

    return test_app


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return TestClient(app, raise_server_exceptions=False)


def test_app_exception_returns_correct_format(client):
    """测试应用异常返回正确格式"""
    response = client.get("/test-error")
    assert response.status_code == 400
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "TMDB_UNAUTHORIZED"
    assert data["error"]["message"] == "TMDB Token 无效"
    assert data["error"]["detail"] == "Token 格式错误"


def test_generic_exception_returns_500(client):
    """测试通用异常返回 500"""
    response = client.get("/test-generic-error")
    assert response.status_code == 500
    data = response.json()
    assert data["error"]["code"] == "UNKNOWN_ERROR"
    assert data["error"]["message"] == "服务器内部错误"
    assert data["error"]["detail"] is None


def test_error_code_enum_values():
    """测试错误码枚举值"""
    assert ErrorCode.SETTINGS_MISSING_TMDB_TOKEN.value == "SETTINGS_MISSING_TMDB_TOKEN"
    assert ErrorCode.TMDB_UNAUTHORIZED.value == "TMDB_UNAUTHORIZED"
    assert ErrorCode.BTDIGG_UNAVAILABLE.value == "BTDIGG_UNAVAILABLE"
    assert ErrorCode.COOKIE_MISSING.value == "115_COOKIE_MISSING"
    assert ErrorCode.DATABASE_ERROR.value == "DATABASE_ERROR"
    assert ErrorCode.UNKNOWN_ERROR.value == "UNKNOWN_ERROR"


def test_app_exception_with_custom_status_code():
    """测试自定义状态码"""
    app = FastAPI()
    app.add_exception_handler(AppException, app_exception_handler)

    @app.get("/test-404")
    async def raise_not_found():
        raise AppException(
            code=ErrorCode.TMDB_NO_MATCH,
            message="未找到匹配影片",
            status_code=404,
        )

    client = TestClient(app)
    response = client.get("/test-404")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "TMDB_NO_MATCH"
