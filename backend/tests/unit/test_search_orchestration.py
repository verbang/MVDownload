# 搜索编排服务单元测试

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.errors import AppException, ErrorCode
from app.services.search_orchestration_service import SearchOrchestrationService


# ---- 辅助函数 ----

def _make_movie_candidate(
    tmdb_id: int = 27205,
    title: str = "Inception",
    localized_title: str | None = "盗梦空间",
    year: int | None = 2010,
    poster_url: str | None = "https://image.tmdb.org/t/p/w500/abc.jpg",
    confidence: int = 90,
    reason: str = "标题完全匹配",
):
    """构造 MovieCandidate 对象"""
    candidate = MagicMock()
    candidate.tmdb_id = tmdb_id
    candidate.title = title
    candidate.localized_title = localized_title
    candidate.year = year
    candidate.poster_url = poster_url
    candidate.confidence = confidence
    candidate.reason = reason
    return candidate


def _make_btdigg_raw(
    title: str = "Inception.2010.1080p.BluRay.x264",
    magnet: str = "magnet:?xt=urn:btih:abc123def456abc123def456abc123def456abc1&dn=Inception",
    size: int = 2147483648,
    seeders: int = 100,
) -> dict:
    """构造 BTDigg 原始结果"""
    return {
        "title": title,
        "magnet": magnet,
        "size": size,
        "seeders": seeders,
        "url": "https://btdig.com/example",
    }


def _make_normalized_resource(
    title: str = "Inception.2010.1080p.BluRay.x264",
    info_hash: str = "abc123def456abc123def456abc123def456abc1",
):
    """构造 NormalizedResource 对象"""
    from app.services.resource_normalizer import NormalizedResource, ResourceTags

    return NormalizedResource(
        title=title,
        magnet_uri=f"magnet:?xt=urn:btih:{info_hash}&dn=Inception",
        info_hash=info_hash,
        size_bytes=2147483648,
        seeders=100,
        tags=ResourceTags(quality="1080p", source="BluRay", codec="H.264"),
    )


# ---- 测试：execute_search 正常流程 ----

@pytest.mark.asyncio
async def test_execute_search_success():
    """正常搜索流程 - 成功返回结果"""
    service = SearchOrchestrationService()

    mock_candidate = _make_movie_candidate()
    mock_raw = _make_btdigg_raw()
    mock_normalized = _make_normalized_resource()
    mock_session = {"id": "session_123", "status": "identifying"}
    mock_movie_record = {
        "id": "movie_1",
        "tmdb_id": 27205,
        "title": "Inception",
        "original_title": "Inception",
        "localized_title": "盗梦空间",
        "year": 2010,
        "poster_url": "https://image.tmdb.org/t/p/w500/abc.jpg",
    }

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
        patch(
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.generate_keywords"
        ) as mock_gen_kw,
        patch(
            "app.services.search_orchestration_service.normalize_resource"
        ) as mock_normalize,
        patch(
            "app.services.search_orchestration_service.rank_resources"
        ) as mock_rank,
        patch(
            "app.services.search_orchestration_service.resource_repository"
        ) as mock_resource_repo,
    ):
        # 设置 mock
        mock_search_repo.create = AsyncMock(return_value=mock_session)
        mock_search_repo.update_status = AsyncMock(return_value=mock_session)
        mock_search_repo.get_by_id = AsyncMock(return_value={**mock_session, "movie_id": "movie_1", "query_title": "盗梦空间", "query_year": 2010, "keywords": None, "error_message": None, "created_at": "2024-01-01T00:00:00Z", "completed_at": None})

        mock_identity.identify = AsyncMock(return_value=[mock_candidate])
        mock_movie_repo.upsert = AsyncMock(return_value=mock_movie_record)
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=None)

        mock_gen_kw.return_value = ["Inception 2010", "盗梦空间 2010"]

        service._btdigg = MagicMock()
        service._btdigg.search = AsyncMock(return_value=[mock_raw])
        service._btdigg.parse_result = MagicMock(
            return_value={
                "provider": "btdigg",
                "title": "Inception.2010.1080p.BluRay.x264",
                "magnet_uri": "magnet:?xt=urn:btih:abc123def456abc123def456abc123def456abc1&dn=Inception",
                "info_hash": "abc123def456abc123def456abc123def456abc1",
                "size_bytes": 2147483648,
                "seeders": 100,
                "detail_url": "https://btdig.com/example",
                "raw": mock_raw,
            }
        )

        mock_normalize.return_value = mock_normalized

        from app.ranking.ranking_engine import RankedResource, ScoreBreakdown, ScoreReasons
        mock_ranked = RankedResource(
            resource=mock_normalized,
            score_total=75.0,
            score_breakdown=ScoreBreakdown(match=80, quality=70, subtitle_audio=60, health=80, provider=60),
            score_reasons=ScoreReasons(match=["匹配"], quality=["1080p"], subtitle_audio=[], health=["做种数 100"], provider=["BTDigg"]),
            match_group="primary",
        )
        mock_rank.return_value = ([mock_ranked], [], [])

        mock_resource_repo.bulk_create = AsyncMock(return_value=1)

        # 执行搜索
        result = await service.execute_search(
            query_title="盗梦空间",
            query_year=2010,
        )

        # 验证结果
        assert result["session_id"] == "session_123"
        assert result["status"] == "completed"
        assert result["movie"]["tmdb_id"] == 27205
        assert result["movie"]["title"] == "Inception"
        assert len(result["keywords"]) == 2
        assert len(result["resources"]["primary"]) == 1
        assert len(result["resources"]["possible"]) == 0

        # 验证调用链
        mock_identity.identify.assert_awaited_once_with("盗梦空间", 2010)
        mock_movie_repo.upsert.assert_awaited_once()
        mock_gen_kw.assert_called_once()
        mock_resource_repo.bulk_create.assert_awaited_once()


@pytest.mark.asyncio
async def test_execute_search_with_tmdb_id():
    """指定 tmdb_id 的搜索流程"""
    service = SearchOrchestrationService()

    mock_session = {"id": "session_456", "status": "identifying"}
    mock_movie_record = {
        "id": "movie_2",
        "tmdb_id": 27205,
        "title": "Inception",
        "original_title": "Inception",
        "localized_title": "盗梦空间",
        "year": 2010,
    }

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
        patch(
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.generate_keywords"
        ) as mock_gen_kw,
        patch(
            "app.services.search_orchestration_service.normalize_resource"
        ) as mock_normalize,
        patch(
            "app.services.search_orchestration_service.rank_resources"
        ) as mock_rank,
        patch(
            "app.services.search_orchestration_service.resource_repository"
        ) as mock_resource_repo,
    ):
        mock_search_repo.create = AsyncMock(return_value=mock_session)
        mock_search_repo.update_status = AsyncMock(return_value=mock_session)
        mock_search_repo.get_by_id = AsyncMock(return_value={**mock_session, "movie_id": "movie_2", "query_title": "Inception", "query_year": 2010, "keywords": None, "error_message": None, "created_at": "2024-01-01T00:00:00Z", "completed_at": None})

        # 数据库中已有该影片
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=mock_movie_record)

        mock_gen_kw.return_value = ["Inception 2010"]

        service._btdigg = MagicMock()
        service._btdigg.search = AsyncMock(return_value=[])
        service._btdigg.parse_result = MagicMock()

        mock_normalize.return_value = None
        mock_rank.return_value = ([], [], [])
        mock_resource_repo.bulk_create = AsyncMock(return_value=0)

        result = await service.execute_search(
            query_title="Inception",
            query_year=2010,
            tmdb_id=27205,
        )

        assert result["session_id"] == "session_456"
        assert result["status"] == "completed"
        # 使用指定的 tmdb_id，不应调用 identify
        mock_identity.identify.assert_not_called()


# ---- 测试：TMDB 无匹配 ----

@pytest.mark.asyncio
async def test_execute_search_tmdb_no_match():
    """TMDB 无匹配 - 抛出 TMDB_NO_MATCH 异常"""
    service = SearchOrchestrationService()

    mock_session = {"id": "session_789", "status": "identifying"}

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
    ):
        mock_search_repo.create = AsyncMock(return_value=mock_session)
        mock_search_repo.update_status = AsyncMock(return_value=mock_session)

        mock_identity.identify = AsyncMock(
            side_effect=AppException(
                code=ErrorCode.TMDB_NO_MATCH,
                message="未找到匹配影片",
                status_code=404,
            )
        )

        with pytest.raises(AppException) as exc_info:
            await service.execute_search(query_title="完全不存在的电影")

        assert exc_info.value.code.value == "TMDB_NO_MATCH"
        # 验证会话被标记为失败
        mock_search_repo.update_status.assert_any_await(
            "session_789", status="failed", error_message="TMDB 未找到匹配影片"
        )


# ---- 测试：BTDigg 超时 ----

@pytest.mark.asyncio
async def test_execute_search_btdigg_timeout():
    """BTDigg 全部超时 - 返回空结果"""
    service = SearchOrchestrationService()

    mock_candidate = _make_movie_candidate()
    mock_session = {"id": "session_timeout", "status": "identifying"}
    mock_movie_record = {
        "id": "movie_1",
        "tmdb_id": 27205,
        "title": "Inception",
        "original_title": "Inception",
        "localized_title": "盗梦空间",
        "year": 2010,
    }

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
        patch(
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.generate_keywords"
        ) as mock_gen_kw,
        patch(
            "app.services.search_orchestration_service.rank_resources"
        ) as mock_rank,
        patch(
            "app.services.search_orchestration_service.resource_repository"
        ) as mock_resource_repo,
    ):
        mock_search_repo.create = AsyncMock(return_value=mock_session)
        mock_search_repo.update_status = AsyncMock(return_value=mock_session)
        mock_search_repo.get_by_id = AsyncMock(return_value={**mock_session, "movie_id": "movie_1", "query_title": "盗梦空间", "query_year": 2010, "keywords": None, "error_message": None, "created_at": "2024-01-01T00:00:00Z", "completed_at": None})

        mock_identity.identify = AsyncMock(return_value=[mock_candidate])
        mock_movie_repo.upsert = AsyncMock(return_value=mock_movie_record)
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=None)

        mock_gen_kw.return_value = ["Inception 2010", "盗梦空间 2010"]

        # BTDigg 搜索全部超时
        service._btdigg = MagicMock()
        service._btdigg.search = AsyncMock(
            side_effect=Exception("连接超时")
        )

        mock_rank.return_value = ([], [], [])
        mock_resource_repo.bulk_create = AsyncMock(return_value=0)

        result = await service.execute_search(
            query_title="盗梦空间",
            query_year=2010,
        )

        # 应该成功返回，但资源为空
        assert result["status"] == "completed"
        assert result["resources"]["primary"] == []
        assert result["resources"]["possible"] == []


# ---- 测试：单条资源解析失败 ----

@pytest.mark.asyncio
async def test_execute_search_parse_failure_skipped():
    """单条资源解析失败 - 跳过该资源继续处理"""
    service = SearchOrchestrationService()

    mock_candidate = _make_movie_candidate()
    mock_session = {"id": "session_parse", "status": "identifying"}
    mock_movie_record = {
        "id": "movie_1",
        "tmdb_id": 27205,
        "title": "Inception",
        "original_title": "Inception",
        "localized_title": "盗梦空间",
        "year": 2010,
    }

    # 一条有效结果和一条无效结果
    valid_raw = _make_btdigg_raw(title="Valid.Resource")
    invalid_raw = {"title": "", "magnet": ""}

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
        patch(
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.generate_keywords"
        ) as mock_gen_kw,
        patch(
            "app.services.search_orchestration_service.normalize_resource"
        ) as mock_normalize,
        patch(
            "app.services.search_orchestration_service.rank_resources"
        ) as mock_rank,
        patch(
            "app.services.search_orchestration_service.resource_repository"
        ) as mock_resource_repo,
    ):
        mock_search_repo.create = AsyncMock(return_value=mock_session)
        mock_search_repo.update_status = AsyncMock(return_value=mock_session)
        mock_search_repo.get_by_id = AsyncMock(return_value={**mock_session, "movie_id": "movie_1", "query_title": "盗梦空间", "query_year": 2010, "keywords": None, "error_message": None, "created_at": "2024-01-01T00:00:00Z", "completed_at": None})

        mock_identity.identify = AsyncMock(return_value=[mock_candidate])
        mock_movie_repo.upsert = AsyncMock(return_value=mock_movie_record)
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=None)

        mock_gen_kw.return_value = ["Inception 2010"]

        service._btdigg = MagicMock()
        service._btdigg.search = AsyncMock(return_value=[valid_raw, invalid_raw])
        service._btdigg.parse_result = MagicMock(
            side_effect=[
                {
                    "provider": "btdigg",
                    "title": "Valid.Resource",
                    "magnet_uri": "magnet:?xt=urn:btih:abc123def456abc123def456abc123def456abc1",
                    "info_hash": "abc123def456abc123def456abc123def456abc1",
                    "size_bytes": 1024,
                    "seeders": 10,
                    "detail_url": None,
                    "raw": valid_raw,
                },
                Exception("解析失败"),
            ]
        )

        mock_normalized = _make_normalized_resource(title="Valid.Resource")
        mock_normalize.return_value = mock_normalized

        mock_rank.return_value = ([], [], [])
        mock_resource_repo.bulk_create = AsyncMock(return_value=0)

        result = await service.execute_search(
            query_title="盗梦空间",
            query_year=2010,
        )

        assert result["status"] == "completed"


# ---- 测试：get_search_result ----

@pytest.mark.asyncio
async def test_get_search_result_success():
    """获取搜索结果 - 成功"""
    service = SearchOrchestrationService()

    mock_session = {
        "id": "session_123",
        "query_title": "盗梦空间",
        "query_year": 2010,
        "movie_id": "movie_1",
        "status": "completed",
        "keywords": ["Inception 2010", "盗梦空间 2010"],
        "error_message": None,
        "created_at": "2024-01-01T00:00:00Z",
        "completed_at": "2024-01-01T00:01:00Z",
    }
    mock_movie = {
        "id": "movie_1",
        "tmdb_id": 27205,
        "title": "Inception",
        "localized_title": "盗梦空间",
        "year": 2010,
    }
    mock_primary = [{"title": "Resource 1", "match_group": "primary", "score_total": 80.0}]
    mock_possible = [{"title": "Resource 2", "match_group": "possible", "score_total": 50.0}]

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.resource_repository"
        ) as mock_resource_repo,
    ):
        mock_search_repo.get_by_id = AsyncMock(return_value=mock_session)
        mock_movie_repo.get_by_id = AsyncMock(return_value=mock_movie)
        mock_resource_repo.get_by_session = AsyncMock(
            side_effect=[mock_primary, mock_possible]
        )

        result = await service.get_search_result("session_123")

        assert result["session_id"] == "session_123"
        assert result["status"] == "completed"
        assert result["movie"]["tmdb_id"] == 27205
        assert len(result["resources"]["primary"]) == 1
        assert len(result["resources"]["possible"]) == 1


@pytest.mark.asyncio
async def test_get_search_result_not_found():
    """获取搜索结果 - 会话不存在"""
    service = SearchOrchestrationService()

    with patch(
        "app.services.search_orchestration_service.search_repository"
    ) as mock_search_repo:
        mock_search_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(AppException) as exc_info:
            await service.get_search_result("nonexistent")

        assert exc_info.value.code.value == "DATABASE_ERROR"
        assert exc_info.value.status_code == 404


# ---- 测试：去重逻辑 ----

@pytest.mark.asyncio
async def test_execute_search_deduplication():
    """搜索流程 - 按 info_hash 去重"""
    service = SearchOrchestrationService()

    mock_candidate = _make_movie_candidate()
    mock_session = {"id": "session_dedup", "status": "identifying"}
    mock_movie_record = {
        "id": "movie_1",
        "tmdb_id": 27205,
        "title": "Inception",
        "original_title": "Inception",
        "localized_title": "盗梦空间",
        "year": 2010,
    }

    # 两条不同关键词返回相同 info_hash 的结果
    raw1 = _make_btdigg_raw(title="Inception.1080p.BluRay", magnet="magnet:?xt=urn:btih:samehash123456789012345678901234567890ab&dn=R1")
    raw2 = _make_btdigg_raw(title="盗梦空间.1080p.BluRay", magnet="magnet:?xt=urn:btih:samehash123456789012345678901234567890ab&dn=R2")

    with (
        patch(
            "app.services.search_orchestration_service.search_repository"
        ) as mock_search_repo,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
        patch(
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.generate_keywords"
        ) as mock_gen_kw,
        patch(
            "app.services.search_orchestration_service.normalize_resource"
        ) as mock_normalize,
        patch(
            "app.services.search_orchestration_service.rank_resources"
        ) as mock_rank,
        patch(
            "app.services.search_orchestration_service.resource_repository"
        ) as mock_resource_repo,
    ):
        mock_search_repo.create = AsyncMock(return_value=mock_session)
        mock_search_repo.update_status = AsyncMock(return_value=mock_session)
        mock_search_repo.get_by_id = AsyncMock(return_value={**mock_session, "movie_id": "movie_1", "query_title": "盗梦空间", "query_year": 2010, "keywords": None, "error_message": None, "created_at": "2024-01-01T00:00:00Z", "completed_at": None})

        mock_identity.identify = AsyncMock(return_value=[mock_candidate])
        mock_movie_repo.upsert = AsyncMock(return_value=mock_movie_record)
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=None)

        mock_gen_kw.return_value = ["Inception 2010", "盗梦空间 2010"]

        service._btdigg = MagicMock()
        service._btdigg.search = AsyncMock(
            side_effect=[[raw1], [raw2]]
        )
        service._btdigg.parse_result = MagicMock(
            side_effect=lambda raw: {
                "provider": "btdigg",
                "title": raw["title"],
                "magnet_uri": raw["magnet"],
                "info_hash": "samehash123456789012345678901234567890ab",
                "size_bytes": 1024,
                "seeders": 10,
                "detail_url": None,
                "raw": raw,
            }
        )

        from app.services.resource_normalizer import NormalizedResource, ResourceTags
        mock_normalize.return_value = NormalizedResource(
            title="Inception.1080p.BluRay",
            magnet_uri="magnet:?xt=urn:btih:samehash123456789012345678901234567890ab",
            info_hash="samehash123456789012345678901234567890ab",
            size_bytes=1024,
            seeders=10,
            tags=ResourceTags(quality="1080p"),
        )

        mock_rank.return_value = ([], [], [])
        mock_resource_repo.bulk_create = AsyncMock(return_value=0)

        result = await service.execute_search(
            query_title="盗梦空间",
            query_year=2010,
        )

        assert result["status"] == "completed"
        # rank_resources 应该只收到 1 个去重后的资源
        call_args = mock_rank.call_args
        assert len(call_args[0][0]) == 1
