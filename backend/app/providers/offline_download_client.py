# 离线下载客户端接口

from abc import ABC, abstractmethod
from typing import Optional


class OfflineDownloadClient(ABC):
    """离线下载客户端抽象基类"""

    @abstractmethod
    async def add_magnet(self, magnet_uri: str, save_dir: Optional[str] = None) -> dict:
        """添加离线下载任务

        Args:
            magnet_uri: magnet 链接
            save_dir: 保存目录（可选）

        Returns:
            {"provider_task_id": str, "status": str}
        """
        pass

    @abstractmethod
    async def get_task(self, provider_task_id: str) -> dict:
        """查询任务状态

        Args:
            provider_task_id: 服务商返回的任务 ID

        Returns:
            {"provider_task_id": str, "status": str, "progress": float|None,
             "file_name": str|None, "size_bytes": int|None, "error_message": str|None}
        """
        pass

    @abstractmethod
    async def list_tasks(self) -> list[dict]:
        """列出所有任务

        Returns:
            [{"provider_task_id": str, "status": str, ...}, ...]
        """
        pass

    @abstractmethod
    async def delete_task(self, provider_task_id: str) -> bool:
        """删除任务

        Args:
            provider_task_id: 服务商返回的任务 ID

        Returns:
            True 表示删除成功
        """
        pass
