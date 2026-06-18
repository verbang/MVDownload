# 下载服务

import uuid
from datetime import datetime, timezone
from typing import Optional

from app.db.connection import db
from app.providers.offline_download_client import OfflineDownloadClient


class DownloadService:
    """下载服务：管理下载任务生命周期"""

    def __init__(self, client: OfflineDownloadClient):
        self._client = client

    async def submit_task(
        self,
        magnet_uri: str,
        save_dir: Optional[str] = None,
        resource_id: Optional[str] = None,
        movie_id: Optional[str] = None,
    ) -> dict:
        """提交下载任务

        Args:
            magnet_uri: magnet 链接
            save_dir: 保存目录（可选）
            resource_id: 关联资源 ID（可选，mock 模式可不传）
            movie_id: 关联电影 ID（可选）

        Returns:
            {"task_id": str, "status": str, "provider_task_id": str}
        """
        now = datetime.now(timezone.utc).isoformat()
        task_id = uuid.uuid4().hex

        # 调用离线下载客户端
        result = await self._client.add_magnet(magnet_uri, save_dir)
        provider_task_id = result["provider_task_id"]
        status = result.get("status", "submitted")

        # 保存到数据库
        # resource_id 可为空（直接提交 magnet 时没有关联资源记录）
        await db.execute(
            """INSERT INTO download_tasks
               (id, resource_id, movie_id, provider, provider_task_id,
                save_dir, status, progress, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                task_id,
                resource_id,
                movie_id,
                "115",
                provider_task_id,
                save_dir,
                status,
                0.0,
                now,
                now,
            ),
        )
        await db.commit()

        return {
            "task_id": task_id,
            "status": status,
            "provider_task_id": provider_task_id,
        }

    async def refresh_task(self, task_id: str) -> dict:
        """刷新单个任务状态

        Args:
            task_id: 本地任务 ID

        Returns:
            更新后的任务信息

        Raises:
            ValueError: 任务不存在
        """
        row = await db.fetchone(
            "SELECT * FROM download_tasks WHERE id = ?", (task_id,)
        )
        if row is None:
            raise ValueError(f"任务 {task_id} 不存在")

        provider_task_id = row["provider_task_id"]
        if not provider_task_id:
            raise ValueError(f"任务 {task_id} 没有关联的远程任务 ID")

        # 查询远程状态
        remote = await self._client.get_task(provider_task_id)

        now = datetime.now(timezone.utc).isoformat()
        remote_status = remote.get("status", "unknown")
        progress = remote.get("progress", row["progress"])
        file_name = remote.get("file_name", row["file_name"])
        size_bytes = remote.get("size_bytes", row["size_bytes"])
        error_message = remote.get("error_message", row["error_message"])

        # 计算完成时间
        completed_at = row["completed_at"]
        if remote_status == "completed" and row["completed_at"] is None:
            completed_at = now

        await db.execute(
            """UPDATE download_tasks
               SET status = ?, progress = ?, file_name = ?, size_bytes = ?,
                   error_message = ?, updated_at = ?, completed_at = ?
               WHERE id = ?""",
            (
                remote_status,
                progress,
                file_name,
                size_bytes,
                error_message,
                now,
                completed_at,
                task_id,
            ),
        )
        await db.commit()

        return await self.get_task(task_id)

    async def get_task(self, task_id: str) -> dict:
        """获取单个任务详情

        Args:
            task_id: 本地任务 ID

        Returns:
            任务信息字典
        """
        row = await db.fetchone(
            "SELECT * FROM download_tasks WHERE id = ?", (task_id,)
        )
        if row is None:
            raise ValueError(f"任务 {task_id} 不存在")

        return {
            "task_id": row["id"],
            "resource_id": row["resource_id"],
            "movie_id": row["movie_id"],
            "provider": row["provider"],
            "provider_task_id": row["provider_task_id"],
            "save_dir": row["save_dir"],
            "status": row["status"],
            "progress": row["progress"],
            "file_name": row["file_name"],
            "size_bytes": row["size_bytes"],
            "error_message": row["error_message"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "completed_at": row["completed_at"],
        }

    async def get_all_tasks(self) -> list[dict]:
        """获取所有下载任务

        Returns:
            任务列表
        """
        rows = await db.fetchall(
            "SELECT * FROM download_tasks ORDER BY created_at DESC"
        )
        return [
            {
                "task_id": row["id"],
                "resource_id": row["resource_id"],
                "movie_id": row["movie_id"],
                "provider": row["provider"],
                "provider_task_id": row["provider_task_id"],
                "save_dir": row["save_dir"],
                "status": row["status"],
                "progress": row["progress"],
                "file_name": row["file_name"],
                "size_bytes": row["size_bytes"],
                "error_message": row["error_message"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "completed_at": row["completed_at"],
            }
            for row in rows
        ]

    async def delete_task(self, task_id: str) -> bool:
        """删除下载任务

        Args:
            task_id: 本地任务 ID

        Returns:
            True 表示删除成功
        """
        row = await db.fetchone(
            "SELECT provider_task_id FROM download_tasks WHERE id = ?", (task_id,)
        )
        if row is None:
            return False

        # 尝试删除远程任务（best effort）
        provider_task_id = row["provider_task_id"]
        if provider_task_id:
            try:
                await self._client.delete_task(provider_task_id)
            except Exception:
                pass  # 远程删除失败不影响本地删除

        # 删除本地记录
        cursor = await db.execute(
            "DELETE FROM download_tasks WHERE id = ?", (task_id,)
        )
        await db.commit()
        return cursor.rowcount > 0


# 全局服务实例（延迟加载，根据 Cookie 自动选择真实/mock 客户端）
def _create_client() -> OfflineDownloadClient:
    """创建 115 客户端，根据 Cookie 是否存在选择真实/mock"""
    try:
        import sqlite3
        from app.core.config import settings as app_settings
        conn = sqlite3.connect(str(app_settings.DATABASE_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = '115_cookie'")
        row = cursor.fetchone()
        conn.close()
        cookie = row[0] if row else None
    except Exception:
        cookie = None

    if cookie:
        from app.providers.client_115 import Client115
        return Client115(cookie=cookie)
    else:
        from app.providers.mock_115_client import Mock115Client
        return Mock115Client()


download_service = DownloadService(_create_client())
