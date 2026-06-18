# 影片识别服务单元测试

from unittest.mock import AsyncMock, patch, MagicMock
import pytest

from app.api.errors import AppException
from app.models.tmdb import MovieCandidate
from app.services.movie_identity_service import MovieIdentityService


# ---- 辅助函数 ----

def _make_candidate(
    tmdb_id: int = 27205,
    title: str = "Inception",
    localized_title: str | None = "盗梦空间",
    year: int | None = 2010,
    poster_url: str | None = "https://image.tmdb.org/t/p/w500/abc.jpg",
    confidence: int = 100,
    reason: str = "标题完全匹配",
) -> MovieCandidate:
    return MovieCandidate(
        tmdb_id=tmdb_id,
        title=title,
        localized_title=localized_title,
        year=year,
        poster_url=poster_url,
        confidence=confidence,
        reason=reason,
    )


def _make_search_result(
    tmdb_id: int = 27205,
    title: str = "Inception",
    original_title: str = "Inception",
    release_date: str = "2010-07-16",
    poster_path: str | None = "/abc.jpg",
) -> dict:
    return {
        "id": tmdb_id,
        "title": title,
        "original_title": original_title,
        "release_date": release_date,
        "poster_path": poster_path,
        "overview": "A movie about dreams",
    }


# ---- 测试：置信度计算 ----

def test_calculate_confidence_exact_match():
    """完全匹配标题 - 置信度 100"""
    score = MovieIdentityService._calculate_confidence("Inception", "Inception")
    assert score == 100


def test_calculate_confidence_exact_match_case_insensitive():
    """完全匹配（忽略大小写） - 置信度 100"""
    score = MovieIdentityService._calculate_confidence("INCEPTION", "inception")
    assert score == 100


def test_calculate_confidence_contains_match():
    """包含匹配 - 置信度 80"""
    score = MovieIdentityService._calculate_confidence("Inception", "Inception 2010")
    assert score == 80


def test_calculate_confidence_contains_match_reverse():
    """反向包含匹配 - 置信度 80"""
    score = MovieIdentityService._calculate_confidence("Inception 2010", "Inception")
    assert score == 80


def test_calculate_confidence_fuzzy_match():
    """模糊匹配 - 置信度 50"""
    # "Incption" vs "Inception" - 相似度约 0.89
    score = MovieIdentityService._calculate_confidence("Incption", "Inception")
    assert score == 50


def test_calculate_confidence_no_match():
    """无匹配 - 置信度 0"""
    score = MovieIdentityService._calculate_confidence("完全不同的电影", "Inception")
    assert score == 0


def test_calculate_confidence_empty_strings():
    """空字符串 - 置信度 0"""
    assert MovieIdentityService._calculate_confidence("", "Inception") == 0
    assert MovieIdentityService._calculate_confidence("Inception", "") == 0


# ---- 测试：识别功能 ----

@pytest.mark.asyncio
async def test_identify_success():
    """识别影片 - 成功返回候选列表"""
    service = MovieIdentityService()

    mock_results = [
        _make_search_result(tmdb_id=27205, title="Inception", original_title="Inception"),
        _make_search_result(tmdb_id=12345, title="盗梦空间", original_title="Inception"),
    ]

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_results

        candidates = await service.identify("盗梦空间", year=2010)

        assert len(candidates) == 2
        # 验证按置信度降序排列
        assert candidates[0].confidence >= candidates[1].confidence
        # 验证候选数据
        assert candidates[0].tmdb_id in (27205, 12345)


@pytest.mark.asyncio
async def test_identify_no_results():
    """识别影片 - 无结果"""
    service = MovieIdentityService()

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = []

        with pytest.raises(AppException) as exc_info:
            await service.identify("完全不存在的电影")

        assert exc_info.value.code.value == "TMDB_NO_MATCH"


@pytest.mark.asyncio
async def test_identify_no_matching_results():
    """识别影片 - 搜索有结果但无匹配，返回置信度为 0 的候选"""
    service = MovieIdentityService()

    mock_results = [
        {"id": 999, "title": "Unrelated Movie", "original_title": "Unrelated Movie",
         "release_date": "2020-01-01", "poster_path": None, "overview": ""},
    ]

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_results

        candidates = await service.identify("完全不匹配的中文名称")

        # 返回所有候选，包括置信度为 0 的
        assert len(candidates) == 1
        assert candidates[0].confidence == 0


@pytest.mark.asyncio
async def test_identify_candidates_sorted_by_confidence():
    """识别影片 - 候选按置信度降序排列"""
    service = MovieIdentityService()

    mock_results = [
        _make_search_result(tmdb_id=1, title="Loosely Related"),
        _make_search_result(tmdb_id=2, title="盗梦空间", original_title="盗梦空间"),
        _make_search_result(tmdb_id=3, title="Inception"),
    ]

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_results

        candidates = await service.identify("盗梦空间", year=2010)

        # 候选应该按置信度降序排列
        for i in range(len(candidates) - 1):
            assert candidates[i].confidence >= candidates[i + 1].confidence


@pytest.mark.asyncio
async def test_identify_with_year_bonus():
    """识别影片 - 带年份查询"""
    service = MovieIdentityService()

    mock_results = [
        _make_search_result(tmdb_id=27205, title="Inception", release_date="2010-07-16"),
    ]

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_results

        candidates = await service.identify("Inception", year=2010)

        assert len(candidates) == 1
        assert candidates[0].year == 2010
        assert "年份一致" in candidates[0].reason


@pytest.mark.asyncio
async def test_identify_year_mismatch():
    """识别影片 - 年份不一致"""
    service = MovieIdentityService()

    mock_results = [
        _make_search_result(tmdb_id=27205, title="Inception", release_date="2010-07-16"),
    ]

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_results

        candidates = await service.identify("Inception", year=2015)

        assert len(candidates) == 1
        assert "年份不一致" in candidates[0].reason


@pytest.mark.asyncio
async def test_identify_preserves_all_fields():
    """识别影片 - 保留所有字段"""
    service = MovieIdentityService()

    mock_results = [
        {
            "id": 27205,
            "title": "Inception",
            "original_title": "Inception",
            "release_date": "2010-07-16",
            "poster_path": "/abc.jpg",
            "overview": "A movie about dreams",
        }
    ]

    with patch.object(service._tmdb_service, "search_movies", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_results

        candidates = await service.identify("Inception")

        assert len(candidates) == 1
        c = candidates[0]
        assert c.tmdb_id == 27205
        assert c.title == "Inception"
        assert c.localized_title == "Inception"
        assert c.year == 2010
        assert "abc.jpg" in c.poster_url
