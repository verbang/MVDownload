# 下载 API 集成测试

import pytest
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.db.connection import Database, db
from app.db.migrations import run_migrations
from app.providers.mock_115_client import Mock115Client
from app.services.download_service import DownloadService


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
    """创建测试客户端，替换全局 db 和 download_service"""
    import app.db.connection as conn_module
    import app.api.routes.downloads as downloads_module
    import app.services.download_service as service_module

    original_db = conn_module.db
    conn_module.db = test_db

    # 同时替换 download_service 模块中的 db 引用（因为 from X import Y 是值绑定）
    original_service_db = service_module.db
    service_module.db = test_db

    # 创建使用测试 DB 的服务
    mock_client = Mock115Client()
    test_service = DownloadService(mock_client)
    original_service = service_module.download_service
    service_module.download_service = test_service
    downloads_module.download_service = test_service

    from app.main import create_app
    app = create_app()
    with TestClient(app) as c:
        yield c

    conn_module.db = original_db
    service_module.db = original_service_db
    service_module.download_service = original_service
    downloads_module.download_service = original_service


def test_submit_download_task(client):
    """测试 POST /api/downloads"""
    response = client.post("/api/downloads", json={
        "magnet_uri": "magnet:?xt=urn:btih:abc123",
        "save_dir": "/Movies",
    })
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "downloading"
    assert "provider_task_id" in data


def test_submit_task_without_save_dir(client):
    """测试 POST /api/downloads 不传 save_dir"""
    response = client.post("/api/downloads", json={
        "magnet_uri": "magnet:?xt=urn:btih:def456",
    })
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data


def test_list_downloads(client):
    """测试 GET /api/downloads"""
    # 先提交两个任务
    client.post("/api/downloads", json={"magnet_uri": "magnet:?xt=urn:btih:aaa"})
    client.post("/api/downloads", json={"magnet_uri": "magnet:?xt=urn:btih:bbb"})

    response = client.get("/api/downloads")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_list_downloads_empty(client):
    """测试 GET /api/downloads 空列表"""
    response = client.get("/api/downloads")
    assert response.status_code == 200
    assert response.json() == []


def test_get_task_detail(client):
    """测试 GET /api/downloads/{task_id}"""
    # 提交任务
    submit_resp = client.post("/api/downloads", json={
        "magnet_uri": "magnet:?xt=urn:btih:ccc",
    })
    task_id = submit_resp.json()["task_id"]

    response = client.get(f"/api/downloads/{task_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == task_id
    assert data["status"] == "downloading"


def test_get_nonexistent_task(client):
    """测试 GET /api/downloads/{task_id} 不存在的任务"""
    response = client.get("/api/downloads/nonexistent_id")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data


def test_refresh_task(client):
    """测试 POST /api/downloads/{task_id}/refresh"""
    submit_resp = client.post("/api/downloads", json={
        "magnet_uri": "magnet:?xt=urn:btih:ddd",
    })
    task_id = submit_resp.json()["task_id"]

    response = client.post(f"/api/downloads/{task_id}/refresh")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "downloading"
    assert data["progress"] == 50.0


def test_delete_task(client):
    """测试 DELETE /api/downloads/{task_id}"""
    submit_resp = client.post("/api/downloads", json={
        "magnet_uri": "magnet:?xt=urn:btih:eee",
    })
    task_id = submit_resp.json()["task_id"]

    response = client.delete(f"/api/downloads/{task_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["deleted"] is True
    assert data["task_id"] == task_id


def test_delete_nonexistent_task(client):
    """测试 DELETE /api/downloads/{task_id} 不存在的任务"""
    response = client.delete("/api/downloads/nonexistent_id")
    assert response.status_code == 404


def test_submit_invalid_request(client):
    """测试提交无效请求（缺少 magnet_uri）"""
    response = client.post("/api/downloads", json={})
    assert response.status_code == 422  # Pydantic validation error


def test_full_lifecycle(client):
    """测试完整生命周期：提交 -> 查询 -> 刷新 -> 刷新 -> 查询完成 -> 删除"""
    # 提交
    submit_resp = client.post("/api/downloads", json={
        "magnet_uri": "magnet:?xt=urn:btih:lifecycle",
        "save_dir": "/Movies/Test",
    })
    task_id = submit_resp.json()["task_id"]

    # 查询初始状态
    detail = client.get(f"/api/downloads/{task_id}").json()
    assert detail["status"] == "downloading"
    assert detail["progress"] == 0.0

    # 第一次刷新 -> 50%
    refreshed = client.post(f"/api/downloads/{task_id}/refresh").json()
    assert refreshed["progress"] == 50.0

    # 第二次刷新 -> completed
    refreshed = client.post(f"/api/downloads/{task_id}/refresh").json()
    assert refreshed["status"] == "completed"
    assert refreshed["progress"] == 100.0
    assert refreshed["completed_at"] is not None

    # 确认列表
    tasks = client.get("/api/downloads").json()
    assert len(tasks) == 1
    assert tasks[0]["status"] == "completed"

    # 删除
    del_resp = client.delete(f"/api/downloads/{task_id}").json()
    assert del_resp["deleted"] is True

    # 确认已删除
    assert client.get("/api/downloads").json() == []
