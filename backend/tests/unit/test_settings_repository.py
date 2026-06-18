# 设置仓储测试

import pytest
import tempfile
from pathlib import Path

from app.db.connection import Database
from app.db.migrations import run_migrations


@pytest.fixture
async def test_db():
    """创建临时测试数据库"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.sqlite3"
        database = Database(db_path)
        await database.connect()
        await run_migrations(database)
        yield database
        await database.disconnect()


@pytest.fixture
async def repository(test_db):
    """创建设置仓储实例（使用测试数据库）"""
    # 临时替换全局 db
    import app.db.connection as conn_module
    import app.db.repositories.settings_repository as repo_module

    original_db = conn_module.db
    conn_module.db = test_db
    repo_module.db = test_db

    from app.db.repositories.settings_repository import SettingsRepository
    yield SettingsRepository()

    # 恢复全局 db
    conn_module.db = original_db
    repo_module.db = original_db


@pytest.mark.asyncio
async def test_set_and_get(repository):
    """测试设置和获取配置"""
    await repository.set("test_key", "test_value")

    result = await repository.get("test_key")
    assert result is not None
    assert result["key"] == "test_key"
    assert result["value"] == "test_value"
    assert result["is_secret"] is False


@pytest.mark.asyncio
async def test_get_secret_masked(repository):
    """测试敏感字段脱敏"""
    await repository.set("tmdb_access_token", "abc123def456ghi789", is_secret=True)

    # 不脱敏
    result = await repository.get("tmdb_access_token", mask_secrets=False)
    assert result["value"] == "abc123def456ghi789"

    # 脱敏
    result = await repository.get("tmdb_access_token", mask_secrets=True)
    assert result["value"] is None
    assert "value_preview" in result
    assert result["value_preview"] != "abc123def456ghi789"


@pytest.mark.asyncio
async def test_get_all(repository):
    """测试获取所有配置"""
    await repository.set("key1", "value1")
    await repository.set("key2", "value2")

    results = await repository.get_all()
    assert len(results) == 2
    keys = [r["key"] for r in results]
    assert "key1" in keys
    assert "key2" in keys


@pytest.mark.asyncio
async def test_update_existing(repository):
    """测试更新已有配置"""
    await repository.set("key", "old_value")
    await repository.set("key", "new_value")

    result = await repository.get("key", mask_secrets=False)
    assert result["value"] == "new_value"


@pytest.mark.asyncio
async def test_delete(repository):
    """测试删除配置"""
    await repository.set("key", "value")
    assert await repository.exists("key") is True

    deleted = await repository.delete("key")
    assert deleted is True
    assert await repository.exists("key") is False


@pytest.mark.asyncio
async def test_exists(repository):
    """测试检查配置是否存在"""
    assert await repository.exists("nonexistent") is False

    await repository.set("existing", "value")
    assert await repository.exists("existing") is True


@pytest.mark.asyncio
async def test_get_nonexistent(repository):
    """测试获取不存在的配置"""
    result = await repository.get("nonexistent")
    assert result is None
