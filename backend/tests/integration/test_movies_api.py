# 影片 API 集成测试

from unittest.mock import AsyncMock, patch
import pytest
from httpx import AsyncClient, ASGITransport

from app.api.errors import AppException, ErrorCode
from app.api.routes.movies import router
from app.main import create_app
from app.models.tmdb import MovieCandidate


# ---- 辅助函数 ----

def _make_test_app():
    """创建测试用 FastAPI 应用"""
    app = create_app()
    return app


def _mock_search_results():
    """构造模拟搜索结果"""
    return [
        {"id": 27205, "title": "Inception", "original_title": "Inception",
         "release_date": "2010-07-16", "poster_path": "/abc.jpg", "overview": "A movie"},
        {"id": 12345, "title": "盗梦空间", "original_title": "Inception",
         "release_date": "2010-09-01", "poster_path": "/def.jpg", "overview": "A movie CN"},
    ]


# ---- 测试：POST /api/movies/identify ----

@pytest.mark.asyncio
async def test_identify_movie_success():
    """识别影片 API - 成功"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.return_value = [
            MovieCandidate(
                tmdb_id=27205,
                title="Inception",
                localized_title="盗梦空间",
                year=2010,
                poster_url="https://image.tmdb.org/t/p/w500/abc.jpg",
                confidence=100,
                reason="标题完全匹配",
            )
        ]

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": "盗梦空间", "year": 2010},
            )

        assert response.status_code == 200
        data = response.json()
        assert "candidates" in data
        assert len(data["candidates"]) == 1
        assert data["candidates"][0]["tmdb_id"] == 27205
        assert data["recommended_tmdb_id"] == 27205


@pytest.mark.asyncio
async def test_identify_movie_multiple_candidates():
    """识别影片 API - 多个候选"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.return_value = [
            MovieCandidate(
                tmdb_id=27205, title="Inception", localized_title="盗梦空间",
                year=2010, poster_url="https://image.tmdb.org/t/p/w500/abc.jpg",
                confidence=100, reason="标题完全匹配",
            ),
            MovieCandidate(
                tmdb_id=12345, title="盗梦空间", localized_title="盗梦空间",
                year=2010, poster_url="https://image.tmdb.org/t/p/w500/def.jpg",
                confidence=80, reason="标题部分匹配",
            ),
        ]

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": "盗梦空间", "year": 2010},
            )

        assert response.status_code == 200
        data = response.json()
        assert len(data["candidates"]) == 2
        assert data["recommended_tmdb_id"] == 27205


@pytest.mark.asyncio
async def test_identify_movie_no_match():
    """识别影片 API - 无匹配"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.side_effect = AppException(
            code=ErrorCode.TMDB_NO_MATCH,
            message="未找到与「完全不存在」匹配的影片",
            status_code=404,
        )

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": "完全不存在的电影"},
            )

        assert response.status_code == 404
        data = response.json()
        assert data["error"]["code"] == "TMDB_NO_MATCH"


@pytest.mark.asyncio
async def test_identify_movie_missing_token():
    """识别影片 API - 缺少 Token"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.side_effect = AppException(
            code=ErrorCode.SETTINGS_MISSING_TMDB_TOKEN,
            message="缺少 TMDB Token",
            status_code=400,
        )

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": "Inception"},
            )

        assert response.status_code == 400
        data = response.json()
        assert data["error"]["code"] == "SETTINGS_MISSING_TMDB_TOKEN"


@pytest.mark.asyncio
async def test_identify_movie_tmdb_unauthorized():
    """识别影片 API - Token 无效"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.side_effect = AppException(
            code=ErrorCode.TMDB_UNAUTHORIZED,
            message="TMDB Token 无效",
            status_code=401,
        )

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": "Inception"},
            )

        assert response.status_code == 401
        data = response.json()
        assert data["error"]["code"] == "TMDB_UNAUTHORIZED"


@pytest.mark.asyncio
async def test_identify_movie_invalid_request():
    """识别影片 API - 无效请求体"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/movies/identify",
            json={"year": 2010},  # 缺少 title 字段
        )

    assert response.status_code == 422  # Pydantic 验证错误


@pytest.mark.asyncio
async def test_identify_movie_empty_title():
    """识别影片 API - 空标题"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.return_value = []

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": ""},
            )

        # 空字符串通过验证但被识别服务处理
        assert response.status_code in (200, 400, 422)


@pytest.mark.asyncio
async def test_identify_movie_response_structure():
    """识别影片 API - 响应结构完整"""
    app = _make_test_app()
    transport = ASGITransport(app=app)

    with patch(
        "app.services.movie_identity_service.movie_identity_service.identify",
        new_callable=AsyncMock,
    ) as mock_identify:
        mock_identify.return_value = [
            MovieCandidate(
                tmdb_id=27205,
                title="Inception",
                localized_title="盗梦空间",
                year=2010,
                poster_url="https://image.tmdb.org/t/p/w500/abc.jpg",
                confidence=96,
                reason="年份一致，中文名和原名匹配",
            )
        ]

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/movies/identify",
                json={"title": "盗梦空间", "year": 2010},
            )

        assert response.status_code == 200
        data = response.json()

        # 验证顶层结构
        assert "candidates" in data
        assert "recommended_tmdb_id" in data

        # 验证候选结构
        candidate = data["candidates"][0]
        assert "tmdb_id" in candidate
        assert "title" in candidate
        assert "localized_title" in candidate
        assert "year" in candidate
        assert "poster_url" in candidate
        assert "confidence" in candidate
        assert "reason" in candidate
