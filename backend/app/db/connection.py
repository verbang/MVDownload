# SQLite 数据库连接

import aiosqlite
from pathlib import Path

from app.core.config import settings


class Database:
    """数据库连接管理"""

    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or settings.DATABASE_PATH
        self._connection: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        """建立数据库连接"""
        # 确保数据目录存在
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._connection = await aiosqlite.connect(str(self.db_path))
        self._connection.row_factory = aiosqlite.Row

        # 启用 WAL 模式，提高并发性能
        await self._connection.execute("PRAGMA journal_mode=WAL")
        # 启用外键约束
        await self._connection.execute("PRAGMA foreign_keys=ON")

    async def disconnect(self) -> None:
        """关闭数据库连接"""
        if self._connection:
            await self._connection.close()
            self._connection = None

    @property
    def connection(self) -> aiosqlite.Connection:
        """获取数据库连接"""
        if self._connection is None:
            raise RuntimeError("数据库未连接，请先调用 connect()")
        return self._connection

    async def execute(self, sql: str, params: tuple = ()) -> aiosqlite.Cursor:
        """执行 SQL 语句"""
        return await self.connection.execute(sql, params)

    async def executemany(self, sql: str, params_list: list[tuple]) -> aiosqlite.Cursor:
        """批量执行 SQL 语句"""
        return await self.connection.executemany(sql, params_list)

    async def fetchone(self, sql: str, params: tuple = ()) -> aiosqlite.Row | None:
        """查询单条记录"""
        cursor = await self.execute(sql, params)
        return await cursor.fetchone()

    async def fetchall(self, sql: str, params: tuple = ()) -> list[aiosqlite.Row]:
        """查询多条记录"""
        cursor = await self.execute(sql, params)
        return await cursor.fetchall()

    async def commit(self) -> None:
        """提交事务"""
        await self.connection.commit()


# 全局数据库实例
db = Database()
