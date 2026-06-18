# 数据库连接和迁移测试

import pytest
import tempfile
from pathlib import Path

from app.db.connection import Database
from app.db.migrations import run_migrations, get_current_version, MIGRATIONS


@pytest.fixture
async def test_db():
    """创建临时测试数据库"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.sqlite3"
        database = Database(db_path)
        await database.connect()
        yield database
        await database.disconnect()


@pytest.mark.asyncio
async def test_database_connect(test_db):
    """测试数据库连接"""
    # 执行简单查询验证连接
    result = await test_db.fetchone("SELECT 1 as num")
    assert result is not None
    assert result["num"] == 1


@pytest.mark.asyncio
async def test_run_migrations(test_db):
    """测试迁移执行"""
    applied = await run_migrations(test_db)

    # 验证所有迁移都已应用
    assert len(applied) == len(MIGRATIONS)

    # 验证迁移历史
    version = await get_current_version(test_db)
    assert version == len(MIGRATIONS)


@pytest.mark.asyncio
async def test_migrations_idempotent(test_db):
    """测试迁移幂等性"""
    # 第一次执行
    await run_migrations(test_db)

    # 第二次执行应该没有新迁移
    applied = await run_migrations(test_db)
    assert len(applied) == 0


@pytest.mark.asyncio
async def test_settings_table_created(test_db):
    """测试 settings 表已创建"""
    await run_migrations(test_db)

    # 尝试插入一条设置
    await test_db.execute(
        "INSERT INTO settings (key, value, is_secret, updated_at) VALUES (?, ?, ?, ?)",
        ("test_key", "test_value", 0, "2024-01-01T00:00:00Z"),
    )
    await test_db.commit()

    # 查询验证
    row = await test_db.fetchone("SELECT * FROM settings WHERE key = ?", ("test_key",))
    assert row is not None
    assert row["value"] == "test_value"


@pytest.mark.asyncio
async def test_movies_table_created(test_db):
    """测试 movies 表已创建"""
    await run_migrations(test_db)

    # 尝试插入一部电影
    await test_db.execute(
        """INSERT INTO movies (id, tmdb_id, title, original_title, year, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("movie_1", 27205, "盗梦空间", "Inception", 2010, "2024-01-01T00:00:00Z"),
    )
    await test_db.commit()

    # 查询验证
    row = await test_db.fetchone("SELECT * FROM movies WHERE tmdb_id = ?", (27205,))
    assert row is not None
    assert row["title"] == "盗梦空间"
