# 搜索 API 集成测试

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.db.connection import Database
from app.db.migrations import run_migrations


@pytest.fixture
async def test_db():
    """创建临时测试数据库"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.sqlite3"
        database = Database(db_path)
        await database.connect()
        # 禁用外键约束以便测试
        await database.execute("PRAGMA foreign_keys = OFF")
        await run_migrations(database)
        yield database
        await database.disconnect()


@pytest.fixture
def client(test_db):
    """创建测试客户端，替换全局 db"""
    import app.db.connection as conn_module
    import app.db.repositories.search_repository as search_repo_module
    import app.db.repositories.resource_repository as resource_repo_module
    import app.db.repositories.movie_repository as movie_repo_module
    import app.services.search_orchestration_service as orchestration_module

    original_db = conn_module.db
    conn_module.db = test_db

    # 替换各仓储模块中的 db 引用
    search_repo_module.db = test_db
    resource_repo_module.db = test_db
    movie_repo_module.db = test_db

    # 创建新的仓储实例（使用测试 DB）
    from app.db.repositories.search_repository import SearchRepository
    from app.db.repositories.resource_repository import ResourceRepository
    from app.db.repositories.movie_repository import MovieRepository

    test_search_repo = SearchRepository()
    test_resource_repo = ResourceRepository()
    test_movie_repo = MovieRepository()

    # 保存原始实例
    original_search_repo = orchestration_module.search_repository
    original_resource_repo = orchestration_module.resource_repository
    original_movie_repo = orchestration_module.movie_repository

    # 替换编排服务中的仓储引用
    orchestration_module.search_repository = test_search_repo
    orchestration_module.resource_repository = test_resource_repo
    orchestration_module.movie_repository = test_movie_repo

    from app.main import create_app
    app = create_app()
    with TestClient(app) as c:
        yield c

    # 恢复原始实例
    conn_module.db = original_db
    search_repo_module.db = original_db
    resource_repo_module.db = original_db
    movie_repo_module.db = original_db
    orchestration_module.search_repository = original_search_repo
    orchestration_module.resource_repository = original_resource_repo
    orchestration_module.movie_repository = original_movie_repo


# ---- 测试：POST /api/searches ----

def test_create_search_success(client):
    """测试 POST /api/searches - 成功创建搜索"""
    mock_candidate = MagicMock()
    mock_candidate.tmdb_id = 27205
    mock_candidate.title = "Inception"
    mock_candidate.localized_title = "盗梦空间"
    mock_candidate.year = 2010
    mock_candidate.poster_url = "https://image.tmdb.org/t/p/w500/abc.jpg"
    mock_candidate.confidence = 90
    mock_candidate.reason = "标题完全匹配"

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
    ):
        mock_identity.identify = AsyncMock(return_value=[mock_candidate])
        mock_movie_repo.upsert = AsyncMock(return_value=mock_movie_record)
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=None)
        mock_gen_kw.return_value = ["Inception 2010", "盗梦空间 2010"]

        # BTDigg 搜索返回空结果（简化测试）
        import app.services.search_orchestration_service as orch_module
        orch_module.search_orchestration_service._btdigg = MagicMock()
        orch_module.search_orchestration_service._btdigg.search = AsyncMock(return_value=[])
        orch_module.search_orchestration_service._btdigg.parse_result = MagicMock()

        mock_rank.return_value = ([], [], [])

        response = client.post("/api/searches", json={
            "query_title": "盗梦空间",
            "query_year": 2010,
        })

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["movie"]["tmdb_id"] == 27205
        assert data["movie"]["title"] == "Inception"
        assert "session_id" in data
        assert "keywords" in data
        assert "resources" in data


def test_create_search_with_tmdb_id(client):
    """测试 POST /api/searches - 指定 tmdb_id"""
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
            "app.services.search_orchestration_service.movie_repository"
        ) as mock_movie_repo,
        patch(
            "app.services.search_orchestration_service.generate_keywords"
        ) as mock_gen_kw,
        patch(
            "app.services.search_orchestration_service.rank_resources"
        ) as mock_rank,
        patch(
            "app.services.search_orchestration_service.movie_identity_service"
        ) as mock_identity,
    ):
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=mock_movie_record)
        mock_gen_kw.return_value = ["Inception 2010"]

        import app.services.search_orchestration_service as orch_module
        orch_module.search_orchestration_service._btdigg = MagicMock()
        orch_module.search_orchestration_service._btdigg.search = AsyncMock(return_value=[])
        orch_module.search_orchestration_service._btdigg.parse_result = MagicMock()

        mock_rank.return_value = ([], [], [])

        response = client.post("/api/searches", json={
            "query_title": "Inception",
            "query_year": 2010,
            "tmdb_id": 27205,
        })

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["movie"]["tmdb_id"] == 27205


def test_create_search_tmdb_no_match(client):
    """测试 POST /api/searches - TMDB 无匹配"""
    with patch(
        "app.services.search_orchestration_service.movie_identity_service"
    ) as mock_identity:
        from app.api.errors import AppException, ErrorCode
        mock_identity.identify = AsyncMock(
            side_effect=AppException(
                code=ErrorCode.TMDB_NO_MATCH,
                message="未找到匹配影片",
                status_code=404,
            )
        )

        response = client.post("/api/searches", json={
            "query_title": "完全不存在的电影名称",
        })

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "TMDB_NO_MATCH"


def test_create_search_invalid_request(client):
    """测试 POST /api/searches - 缺少必填字段"""
    response = client.post("/api/searches", json={})
    assert response.status_code == 422


# ---- 测试：GET /api/searches/{session_id} ----

def test_get_search_result_success(client):
    """测试 GET /api/searches/{session_id} - 成功获取"""
    # 先创建一个搜索会话
    mock_candidate = MagicMock()
    mock_candidate.tmdb_id = 27205
    mock_candidate.title = "Inception"
    mock_candidate.localized_title = "盗梦空间"
    mock_candidate.year = 2010
    mock_candidate.poster_url = "https://image.tmdb.org/t/p/w500/abc.jpg"
    mock_candidate.confidence = 90
    mock_candidate.reason = "标题完全匹配"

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
    ):
        mock_identity.identify = AsyncMock(return_value=[mock_candidate])
        mock_movie_repo.upsert = AsyncMock(return_value=mock_movie_record)
        mock_movie_repo.get_by_tmdb_id = AsyncMock(return_value=None)
        mock_movie_repo.get_by_id = AsyncMock(return_value=mock_movie_record)
        mock_gen_kw.return_value = ["Inception 2010"]

        import app.services.search_orchestration_service as orch_module
        orch_module.search_orchestration_service._btdigg = MagicMock()
        orch_module.search_orchestration_service._btdigg.search = AsyncMock(return_value=[])
        orch_module.search_orchestration_service._btdigg.parse_result = MagicMock()

        mock_rank.return_value = ([], [], [])

        # 创建搜索
        create_resp = client.post("/api/searches", json={
            "query_title": "盗梦空间",
            "query_year": 2010,
        })
        session_id = create_resp.json()["session_id"]

        # 获取搜索结果
        response = client.get(f"/api/searches/{session_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == session_id
        assert data["status"] == "completed"
        assert data["query_title"] == "盗梦空间"


def test_get_search_result_not_found(client):
    """测试 GET /api/searches/{session_id} - 会话不存在"""
    response = client.get("/api/searches/nonexistent_id")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "DATABASE_ERROR"
