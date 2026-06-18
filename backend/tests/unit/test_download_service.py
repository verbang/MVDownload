# 下载服务单元测试

import pytest
import tempfile
from pathlib import Path

from app.db.connection import Database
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
async def mock_client():
    """创建 Mock 115 客户端"""
    return Mock115Client()


@pytest.fixture
async def service(test_db, mock_client):
    """创建下载服务实例（使用测试数据库和 mock 客户端）"""
    import app.db.connection as conn_module
    import app.services.download_service as service_module

    original_db = conn_module.db
    conn_module.db = test_db
    original_service_db = service_module.db
    service_module.db = test_db

    svc = DownloadService(mock_client)
    yield svc

    conn_module.db = original_db
    service_module.db = original_service_db


@pytest.mark.asyncio
async def test_submit_task(service):
    """测试提交下载任务"""
    result = await service.submit_task(
        magnet_uri="magnet:?xt=urn:btih:abc123",
        save_dir="/Movies",
    )
    assert "task_id" in result
    assert result["status"] == "downloading"
    assert "provider_task_id" in result


@pytest.mark.asyncio
async def test_submit_task_returns_valid_task(service):
    """测试提交任务后能查到任务"""
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:def456")
    task_id = result["task_id"]

    task = await service.get_task(task_id)
    assert task["task_id"] == task_id
    assert task["status"] == "downloading"
    assert task["provider"] == "115"
    # resource_id 可为空（直接提交 magnet 时没有关联资源记录）


@pytest.mark.asyncio
async def test_get_all_tasks_empty(service):
    """测试空任务列表"""
    tasks = await service.get_all_tasks()
    assert tasks == []


@pytest.mark.asyncio
async def test_get_all_tasks(service):
    """测试获取所有任务"""
    await service.submit_task(magnet_uri="magnet:?xt=urn:btih:aaa")
    await service.submit_task(magnet_uri="magnet:?xt=urn:btih:bbb")

    tasks = await service.get_all_tasks()
    assert len(tasks) == 2
    # 按 created_at DESC 排序
    assert tasks[0]["created_at"] >= tasks[1]["created_at"]


@pytest.mark.asyncio
async def test_refresh_task_downloading(service):
    """测试刷新任务状态：downloading -> downloading(50%)"""
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:ccc")
    task_id = result["task_id"]

    # 第一次刷新：0% -> 50%
    updated = await service.refresh_task(task_id)
    assert updated["status"] == "downloading"
    assert updated["progress"] == 50.0
    assert updated["file_name"] == "mock_file.mkv"


@pytest.mark.asyncio
async def test_refresh_task_completed(service):
    """测试刷新任务状态：downloading -> completed"""
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:ddd")
    task_id = result["task_id"]

    # 刷新两次进入 completed
    await service.refresh_task(task_id)
    completed = await service.refresh_task(task_id)
    assert completed["status"] == "completed"
    assert completed["progress"] == 100.0
    assert completed["completed_at"] is not None


@pytest.mark.asyncio
async def test_refresh_nonexistent_task(service):
    """测试刷新不存在的任务"""
    with pytest.raises(ValueError, match="不存在"):
        await service.refresh_task("nonexistent_id")


@pytest.mark.asyncio
async def test_delete_task(service):
    """测试删除任务"""
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:eee")
    task_id = result["task_id"]

    deleted = await service.delete_task(task_id)
    assert deleted is True

    # 确认已删除
    with pytest.raises(ValueError, match="不存在"):
        await service.get_task(task_id)


@pytest.mark.asyncio
async def test_delete_nonexistent_task(service):
    """测试删除不存在的任务"""
    deleted = await service.delete_task("nonexistent_id")
    assert deleted is False


@pytest.mark.asyncio
async def test_mock_client_call_log(service, mock_client):
    """测试 mock 客户端调用日志"""
    await service.submit_task(magnet_uri="magnet:?xt=urn:btih:fff")
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:ggg")
    await service.refresh_task(result["task_id"])

    log = mock_client.get_call_log()
    assert len(log) >= 3
    assert log[0]["method"] == "add_magnet"
    assert log[1]["method"] == "add_magnet"
    assert log[2]["method"] == "get_task"


@pytest.mark.asyncio
async def test_task_save_dir(service):
    """测试保存目录"""
    result = await service.submit_task(
        magnet_uri="magnet:?xt=urn:btih:hhh",
        save_dir="/Movies/Action",
    )
    task = await service.get_task(result["task_id"])
    assert task["save_dir"] == "/Movies/Action"


@pytest.mark.asyncio
async def test_task_without_save_dir(service):
    """测试不传保存目录"""
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:iii")
    task = await service.get_task(result["task_id"])
    assert task["save_dir"] is None


@pytest.mark.asyncio
async def test_delete_task_also_deletes_remote(service, mock_client):
    """测试删除本地任务也会调用远程删除"""
    result = await service.submit_task(magnet_uri="magnet:?xt=urn:btih:jjj")
    task_id = result["task_id"]

    await service.delete_task(task_id)

    log = mock_client.get_call_log()
    delete_calls = [c for c in log if c["method"] == "delete_task"]
    assert len(delete_calls) == 1
