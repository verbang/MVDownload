# 搜索会话仓储

import json
import uuid
from datetime import datetime, timezone

from app.db.connection import db


class SearchRepository:
    """搜索会话仓储类"""

    async def create(
        self,
        query_title: str,
        query_year: int | None = None,
        movie_id: str | None = None,
        status: str = "identifying",
    ) -> dict:
        """创建搜索会话

        Args:
            query_title: 查询标题
            query_year: 查询年份（可选）
            movie_id: 关联影片 ID（可选）
            status: 初始状态，默认 identifying

        Returns:
            创建的搜索会话记录
        """
        session_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()

        await db.execute(
            """INSERT INTO search_sessions
               (id, query_title, query_year, movie_id, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, query_title, query_year, movie_id, status, now),
        )
        await db.commit()

        row = await db.fetchone(
            "SELECT * FROM search_sessions WHERE id = ?", (session_id,)
        )
        return self._row_to_dict(row) if row else {}

    async def update_status(
        self,
        session_id: str,
        status: str,
        error_message: str | None = None,
        keywords: list[str] | None = None,
    ) -> dict | None:
        """更新搜索会话状态

        Args:
            session_id: 会话 ID
            status: 新状态
            error_message: 错误信息（可选）
            keywords: 关键词列表（可选，存储为 JSON）

        Returns:
            更新后的会话记录，不存在返回 None
        """
        now = datetime.now(timezone.utc).isoformat()
        keywords_json = json.dumps(keywords, ensure_ascii=False) if keywords else None

        # 如果是终态，设置 completed_at
        completed_at = now if status in ("completed", "failed") else None

        await db.execute(
            """UPDATE search_sessions
               SET status = ?, error_message = ?, keywords_json = ?, completed_at = ?
               WHERE id = ?""",
            (status, error_message, keywords_json, completed_at, session_id),
        )
        await db.commit()

        row = await db.fetchone(
            "SELECT * FROM search_sessions WHERE id = ?", (session_id,)
        )
        return self._row_to_dict(row) if row else None

    async def get_by_id(self, session_id: str) -> dict | None:
        """获取搜索会话详情

        Args:
            session_id: 会话 ID

        Returns:
            会话记录字典，不存在返回 None
        """
        row = await db.fetchone(
            "SELECT * FROM search_sessions WHERE id = ?", (session_id,)
        )
        return self._row_to_dict(row) if row else None

    async def get_all(self, limit: int = 50) -> list[dict]:
        """获取搜索历史列表

        Args:
            limit: 返回数量上限

        Returns:
            按创建时间降序排列的会话列表
        """
        rows = await db.fetchall(
            "SELECT * FROM search_sessions ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [self._row_to_dict(row) for row in rows]

    async def delete(self, session_id: str) -> bool:
        """删除搜索会话

        Args:
            session_id: 会话 ID

        Returns:
            True 表示删除成功
        """
        cursor = await db.execute(
            "DELETE FROM search_sessions WHERE id = ?", (session_id,)
        )
        await db.commit()
        return cursor.rowcount > 0

    @staticmethod
    def _row_to_dict(row) -> dict:
        """将数据库行转换为字典"""
        keywords = None
        if row["keywords_json"]:
            try:
                keywords = json.loads(row["keywords_json"])
            except (json.JSONDecodeError, TypeError):
                keywords = None

        return {
            "id": row["id"],
            "query_title": row["query_title"],
            "query_year": row["query_year"],
            "movie_id": row["movie_id"],
            "status": row["status"],
            "keywords": keywords,
            "error_message": row["error_message"],
            "created_at": row["created_at"],
            "completed_at": row["completed_at"],
        }


# 全局仓储实例
search_repository = SearchRepository()
