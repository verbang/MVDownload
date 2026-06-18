# 搜索历史 API 集成测试

import json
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
    import app.db.repositories.settings_repository as settings_repo_module
    import app.services.search_orchestration_service as orchestration_module
    import app.api.routes.history as history_module

    original_db = conn_module.db
    conn_module.db = test_db

    search_repo_module.db = test_db
    resource_repo_module.db = test_db
    movie_repo_module.db = test_db
    settings_repo_module.db = test_db

    from app.db.repositories.search_repository import SearchRepository
    from app.db.repositories.resource_repository import ResourceRepository
    from app.db.repositories.movie_repository import MovieRepository

    test_search_repo = SearchRepository()
    test_resource_repo = ResourceRepository()
    test_movie_repo = MovieRepository()

    original_search_repo = orchestration_module.search_repository
    original_resource_repo = orchestration_module.resource_repository
    original_movie_repo = orchestration_module.movie_repository

    orchestration_module.search_repository = test_search_repo
    orchestration_module.resource_repository = test_resource_repo
    orchestration_module.movie_repository = test_movie_repo

    # 同步替换 history 路由中的仓储引用
    original_history_movie = history_module.movie_repository
    original_history_resource = history_module.resource_repository
    original_history_search = history_module.search_repository
    original_history_db = history_module.db
    history_module.movie_repository = test_movie_repo
    history_module.resource_repository = test_resource_repo
    history_module.search_repository = test_search_repo
    history_module.db = test_db

    from app.main import create_app
    app = create_app()
    with TestClient(app) as c:
        yield c

    conn_module.db = original_db
    search_repo_module.db = original_db
    resource_repo_module.db = original_db
    movie_repo_module.db = original_db
    settings_repo_module.db = original_db
    orchestration_module.search_repository = original_search_repo
    orchestration_module.resource_repository = original_resource_repo
    orchestration_module.movie_repository = original_movie_repo
    history_module.movie_repository = original_history_movie
    history_module.resource_repository = original_history_resource
    history_module.search_repository = original_history_search
    history_module.db = original_history_db


def _create_search_with_resources(client, test_db, suffix=""):
    """辅助函数：创建一个带资源的搜索会话，返回 session_id

    直接在测试 DB 文件上用 sqlite3 写入搜索会话和影片记录，
    不依赖搜索编排服务（避免 mock 复杂性）。
    """
    import json
    import sqlite3
    import uuid
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()
    movie_id = uuid.uuid4().hex
    session_id = uuid.uuid4().hex
    tmdb_id = 27205 + hash(suffix) % 1000  # 每次调用使用不同的 tmdb_id

    # 用独立的 sqlite3 连接写入测试 DB 文件（避免 aiosqlite 线程限制）
    conn = sqlite3.connect(str(test_db.db_path))
    try:
        cursor = conn.cursor()

        cursor.execute(
            """INSERT INTO movies (id, tmdb_id, title, original_title, localized_title,
               year, poster_url, overview, raw_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (movie_id, tmdb_id, "Inception", "Inception", "盗梦空间",
             2010, "https://image.tmdb.org/t/p/w500/abc.jpg", None, None, now),
        )

        keywords_json = json.dumps(["Inception 2010", "盗梦空间 2010"], ensure_ascii=False)
        cursor.execute(
            """INSERT INTO search_sessions
               (id, query_title, query_year, movie_id, status, keywords_json,
                error_message, created_at, completed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (session_id, "盗梦空间", 2010, movie_id, "completed",
             keywords_json, None, now, now),
        )

        conn.commit()
    finally:
        conn.close()

    return session_id


# ---- 测试：GET /api/history/searches ----

def test_get_history_empty(client, test_db):
    """测试获取空历史列表"""
    response = client.get("/api/history/searches")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0


def test_get_history_list(client, test_db):
    """测试获取历史列表 - 包含搜索记录"""
    session_id = _create_search_with_resources(client, test_db)

    response = client.get("/api/history/searches")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1

    # 找到刚创建的记录
    item = next((h for h in data if h["session_id"] == session_id), None)
    assert item is not None
    assert item["query_title"] == "盗梦空间"
    assert item["query_year"] == 2010
    assert item["movie_title"] == "Inception"
    assert item["status"] == "completed"
    assert "created_at" in item
    assert "resource_count" in item
    assert "primary_count" in item
    assert "possible_count" in item
    assert "has_download" in item


def test_get_history_order(client, test_db):
    """测试历史列表按创建时间倒序"""
    _create_search_with_resources(client, test_db, suffix="first")
    _create_search_with_resources(client, test_db, suffix="second")

    response = client.get("/api/history/searches")
    data = response.json()
    assert len(data) >= 2
    assert data[0]["created_at"] >= data[1]["created_at"]


# ---- 测试：GET /api/history/searches/{session_id} ----

def test_get_history_detail(client, test_db):
    """测试获取历史详情"""
    session_id = _create_search_with_resources(client, test_db)

    response = client.get(f"/api/history/searches/{session_id}")
    assert response.status_code == 200
    data = response.json()

    assert data["session_id"] == session_id
    assert data["query_title"] == "盗梦空间"
    assert data["query_year"] == 2010
    assert data["status"] == "completed"
    assert "movie" in data
    assert "keywords" in data
    assert "resources" in data
    assert "primary" in data["resources"]
    assert "possible" in data["resources"]
    assert "created_at" in data
    assert "completed_at" in data


def test_get_history_detail_keywords(client, test_db):
    """测试历史详情包含关键词列表"""
    session_id = _create_search_with_resources(client, test_db)

    response = client.get(f"/api/history/searches/{session_id}")
    data = response.json()

    assert isinstance(data["keywords"], list)
    assert "Inception 2010" in data["keywords"]
    assert "盗梦空间 2010" in data["keywords"]


def test_get_history_detail_movie_info(client, test_db):
    """测试历史详情包含影片信息"""
    session_id = _create_search_with_resources(client, test_db)

    response = client.get(f"/api/history/searches/{session_id}")
    data = response.json()

    movie = data["movie"]
    assert movie is not None
    assert movie["tmdb_id"] == 27205
    assert movie["title"] == "Inception"


def test_get_history_detail_not_found(client, test_db):
    """测试历史详情 - 会话不存在"""
    response = client.get("/api/history/searches/nonexistent_id")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "DATABASE_ERROR"


# ---- 测试：DELETE /api/history/searches/{session_id} ----

def test_delete_history(client, test_db):
    """测试删除搜索历史"""
    session_id = _create_search_with_resources(client, test_db)

    response = client.get(f"/api/history/searches/{session_id}")
    assert response.status_code == 200

    response = client.delete(f"/api/history/searches/{session_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert data["deleted"] is True

    response = client.get(f"/api/history/searches/{session_id}")
    assert response.status_code == 404


def test_delete_history_not_found(client, test_db):
    """测试删除不存在的历史"""
    response = client.delete("/api/history/searches/nonexistent_id")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "DATABASE_ERROR"


def test_delete_history_removes_from_list(client, test_db):
    """测试删除后不再出现在历史列表中"""
    session_id = _create_search_with_resources(client, test_db)

    client.delete(f"/api/history/searches/{session_id}")

    response = client.get("/api/history/searches")
    data = response.json()
    ids = [h["session_id"] for h in data]
    assert session_id not in ids
