# TMDB 服务单元测试

from unittest.mock import AsyncMock, patch, MagicMock
import httpx
import pytest

from app.api.errors import AppException
from app.services.tmdb_service import TMDBService


# ---- 辅助函数 ----

def _make_search_response(results: list[dict]) -> httpx.Response:
    """构造搜索 API 响应"""
    return httpx.Response(
        status_code=200,
        json={"results": results, "total_results": len(results)},
        request=httpx.Request("GET", "https://api.themoviedb.org/3/search/movie"),
    )


def _make_movie_details(tmdb_id: int = 27205) -> httpx.Response:
    """构造电影详情 API 响应"""
    return httpx.Response(
        status_code=200,
        json={
            "id": tmdb_id,
            "title": "Inception",
            "original_title": "Inception",
            "release_date": "2010-07-16",
            "poster_path": "/9gk7adHYeDvHkCSEhniJIssEIa.jpg",
            "overview": "A thief who steals corporate secrets...",
            "genres": [{"id": 28, "name": "Action"}],
        },
        request=httpx.Request("GET", f"https://api.themoviedb.org/3/movie/{tmdb_id}"),
    )


def _make_error_response(status_code: int) -> httpx.Response:
    """构造错误响应"""
    return httpx.Response(
        status_code=status_code,
        json={"status_message": "Error"},
        request=httpx.Request("GET", "https://api.themoviedb.org/3/search/movie"),
    )


# ---- 测试：搜索电影 ----

@pytest.mark.asyncio
async def test_search_movies_success():
    """搜索电影 - 成功返回结果"""
    service = TMDBService()

    mock_response = _make_search_response([
        {"id": 27205, "title": "Inception", "original_title": "Inception",
         "release_date": "2010-07-16", "poster_path": "/abc.jpg"},
        {"id": 12345, "title": "盗梦空间", "original_title": "盗梦空间",
         "release_date": "2010-09-01", "poster_path": "/def.jpg"},
    ])

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        results = await service.search_movies("盗梦空间", year=2010)

        assert len(results) == 2
        assert results[0]["id"] == 27205
        assert results[1]["id"] == 12345
        mock_client.get.assert_called_once_with(
            "/search/movie", params={"query": "盗梦空间", "language": "zh-CN", "year": 2010}
        )


@pytest.mark.asyncio
async def test_search_movies_empty_results():
    """搜索电影 - 无结果"""
    service = TMDBService()

    mock_response = _make_search_response([])

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        results = await service.search_movies("不存在的电影")

        assert results == []


@pytest.mark.asyncio
async def test_search_movies_no_year():
    """搜索电影 - 不带年份参数"""
    service = TMDBService()

    mock_response = _make_search_response([
        {"id": 1, "title": "Test Movie", "original_title": "Test Movie",
         "release_date": "2020-01-01", "poster_path": None},
    ])

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        results = await service.search_movies("Test Movie")

        assert len(results) == 1
        mock_client.get.assert_called_once_with(
            "/search/movie", params={"query": "Test Movie", "language": "zh-CN"}
        )


# ---- 测试：获取电影详情 ----

@pytest.mark.asyncio
async def test_get_movie_details_success():
    """获取电影详情 - 成功"""
    service = TMDBService()

    mock_response = _make_movie_details(27205)

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        details = await service.get_movie_details(27205)

        assert details["id"] == 27205
        assert details["title"] == "Inception"


@pytest.mark.asyncio
async def test_get_movie_details_not_found():
    """获取电影详情 - 未找到"""
    service = TMDBService()

    mock_response = _make_error_response(404)

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        with pytest.raises(AppException) as exc_info:
            await service.get_movie_details(999999)

        assert exc_info.value.code.value == "TMDB_NO_MATCH"


# ---- 测试：HTTP 错误处理 ----

@pytest.mark.asyncio
async def test_search_movies_unauthorized():
    """搜索电影 - Token 无效"""
    service = TMDBService()

    mock_response = _make_error_response(401)

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        with pytest.raises(AppException) as exc_info:
            await service.search_movies("test")

        assert exc_info.value.code.value == "TMDB_UNAUTHORIZED"


@pytest.mark.asyncio
async def test_search_movies_rate_limited():
    """搜索电影 - 限流"""
    service = TMDBService()

    mock_response = _make_error_response(429)

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        with pytest.raises(AppException) as exc_info:
            await service.search_movies("test")

        assert exc_info.value.code.value == "TMDB_RATE_LIMITED"


@pytest.mark.asyncio
async def test_search_movies_server_error():
    """搜索电影 - 服务器错误"""
    service = TMDBService()

    mock_response = _make_error_response(500)

    with patch.object(service, "_get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        with pytest.raises(AppException) as exc_info:
            await service.search_movies("test")

        assert exc_info.value.code.value == "TMDB_REQUEST_FAILED"


# ---- 测试：Token 获取 ----

@pytest.mark.asyncio
async def test_get_token_missing():
    """获取 Token - 缺少配置"""
    service = TMDBService()

    with patch("app.services.tmdb_service.settings_repository") as mock_repo:
        mock_repo.get = AsyncMock(return_value=None)

        with pytest.raises(AppException) as exc_info:
            await service._get_token()

        assert exc_info.value.code.value == "SETTINGS_MISSING_TMDB_TOKEN"


# ---- 测试：URL 构建和别名提取 ----

def test_build_poster_url_with_path():
    """构建海报 URL - 有路径"""
    service = TMDBService()
    url = service._build_poster_url("/abc.jpg")
    assert url == "https://image.tmdb.org/t/p/w500/abc.jpg"


def test_build_poster_url_without_path():
    """构建海报 URL - 无路径"""
    service = TMDBService()
    url = service._build_poster_url(None)
    assert url is None


def test_extract_aliases():
    """提取别名"""
    service = TMDBService()
    data = {
        "title": "Inception",
        "original_title": "Inception",
        "aliases": ["盗梦空间", "奠基"],
    }
    aliases = service._extract_aliases(data)
    assert "Inception" in aliases
    assert "盗梦空间" in aliases
    assert "奠基" in aliases


def test_build_candidate_from_search():
    """从搜索结果构建候选"""
    service = TMDBService()
    data = {
        "id": 27205,
        "title": "Inception",
        "original_title": "Inception",
        "release_date": "2010-07-16",
        "poster_path": "/abc.jpg",
    }
    candidate = service.build_candidate_from_search(data)
    assert candidate.tmdb_id == 27205
    assert candidate.title == "Inception"
    assert candidate.year == 2010
    assert "abc.jpg" in candidate.poster_url
