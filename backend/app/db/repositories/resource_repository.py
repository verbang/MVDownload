# 资源仓储

import json
import uuid
from datetime import datetime, timezone

from app.db.connection import db


class ResourceRepository:
    """资源仓储类"""

    async def bulk_create(self, resources: list[dict]) -> int:
        """批量插入资源

        Args:
            resources: 资源数据列表，每个 dict 应包含:
                - session_id: 搜索会话 ID
                - provider: 提供商名称
                - title: 资源标题
                - magnet_uri: magnet 链接
                - info_hash: 信息哈希
                - size_bytes: 文件大小（可选）
                - seeders: 做种数（可选）
                - files: 文件列表（可选，存储为 JSON）
                - tags: 标签字典（可选，存储为 JSON）
                - match_group: 匹配分组
                - score_total: 综合评分（可选）
                - score_breakdown: 评分明细字典（可选，存储为 JSON）
                - score_reasons: 评分理由字典（可选，存储为 JSON）
                - detail_url: 详情链接（可选）
                - raw: 原始数据字典（可选，存储为 JSON）

        Returns:
            插入的记录数
        """
        if not resources:
            return 0

        now = datetime.now(timezone.utc).isoformat()
        count = 0

        for res in resources:
            resource_id = uuid.uuid4().hex
            files_json = json.dumps(res.get("files"), ensure_ascii=False) if res.get("files") else None
            tags_json = json.dumps(res.get("tags"), ensure_ascii=False) if res.get("tags") else None
            breakdown_json = json.dumps(res.get("score_breakdown"), ensure_ascii=False) if res.get("score_breakdown") else None
            reasons_json = json.dumps(res.get("score_reasons"), ensure_ascii=False) if res.get("score_reasons") else None
            raw_json = json.dumps(res.get("raw"), ensure_ascii=False) if res.get("raw") else None

            await db.execute(
                """INSERT OR IGNORE INTO resources
                   (id, session_id, provider, title, magnet_uri, info_hash,
                    size_bytes, seeders, files_json, tags_json,
                    match_group, score_total, score_breakdown_json, score_reasons_json,
                    detail_url, raw_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    resource_id,
                    res["session_id"],
                    res["provider"],
                    res["title"],
                    res["magnet_uri"],
                    res["info_hash"],
                    res.get("size_bytes"),
                    res.get("seeders"),
                    files_json,
                    tags_json,
                    res["match_group"],
                    res.get("score_total"),
                    breakdown_json,
                    reasons_json,
                    res.get("detail_url"),
                    raw_json,
                    now,
                ),
            )
            count += 1

        await db.commit()
        return count

    async def get_by_session(
        self, session_id: str, match_group: str | None = None
    ) -> list[dict]:
        """按会话获取资源

        Args:
            session_id: 搜索会话 ID
            match_group: 匹配分组过滤（可选，如 'primary', 'possible'）

        Returns:
            资源列表
        """
        if match_group:
            rows = await db.fetchall(
                """SELECT * FROM resources
                   WHERE session_id = ? AND match_group = ?
                   ORDER BY score_total DESC""",
                (session_id, match_group),
            )
        else:
            rows = await db.fetchall(
                """SELECT * FROM resources
                   WHERE session_id = ?
                   ORDER BY score_total DESC""",
                (session_id,),
            )
        return [self._row_to_dict(row) for row in rows]

    async def get_by_id(self, resource_id: str) -> dict | None:
        """获取单个资源

        Args:
            resource_id: 资源 ID

        Returns:
            资源记录字典，不存在返回 None
        """
        row = await db.fetchone(
            "SELECT * FROM resources WHERE id = ?", (resource_id,)
        )
        return self._row_to_dict(row) if row else None

    async def delete_by_session(self, session_id: str) -> int:
        """删除会话下所有资源

        Args:
            session_id: 搜索会话 ID

        Returns:
            删除的记录数
        """
        cursor = await db.execute(
            "DELETE FROM resources WHERE session_id = ?", (session_id,)
        )
        await db.commit()
        return cursor.rowcount

    @staticmethod
    def _row_to_dict(row) -> dict:
        """将数据库行转换为字典"""
        # 解析 JSON 字段
        def _load_json(value):
            if value is None:
                return None
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return None

        return {
            "id": row["id"],
            "session_id": row["session_id"],
            "provider": row["provider"],
            "title": row["title"],
            "magnet_uri": row["magnet_uri"],
            "info_hash": row["info_hash"],
            "size_bytes": row["size_bytes"],
            "seeders": row["seeders"],
            "files": _load_json(row["files_json"]),
            "tags": _load_json(row["tags_json"]),
            "match_group": row["match_group"],
            "score_total": row["score_total"],
            "score_breakdown": _load_json(row["score_breakdown_json"]),
            "score_reasons": _load_json(row["score_reasons_json"]),
            "detail_url": row["detail_url"],
            "raw": _load_json(row["raw_json"]),
            "created_at": row["created_at"],
        }


# 全局仓储实例
resource_repository = ResourceRepository()
