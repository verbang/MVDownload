# Mock 115 下载客户端

import uuid
from typing import Optional

from app.providers.offline_download_client import OfflineDownloadClient


class Mock115Client(OfflineDownloadClient):
    """模拟 115 离线下载客户端，用于测试和开发"""

    def __init__(self):
        self._tasks: dict[str, dict] = {}
        self._call_log: list[dict] = []

    async def add_magnet(self, magnet_uri: str, save_dir: Optional[str] = None) -> dict:
        """模拟添加离线下载任务"""
        self._call_log.append({
            "method": "add_magnet",
            "magnet_uri": magnet_uri,
            "save_dir": save_dir,
        })

        provider_task_id = uuid.uuid4().hex
        self._tasks[provider_task_id] = {
            "provider_task_id": provider_task_id,
            "status": "downloading",
            "progress": 0.0,
            "file_name": None,
            "size_bytes": None,
            "error_message": None,
            "_step": 0,
        }
        return {
            "provider_task_id": provider_task_id,
            "status": "downloading",
        }

    async def get_task(self, provider_task_id: str) -> dict:
        """模拟查询任务状态，自动从 downloading 推进到 completed"""
        self._call_log.append({
            "method": "get_task",
            "provider_task_id": provider_task_id,
        })

        if provider_task_id not in self._tasks:
            return {
                "provider_task_id": provider_task_id,
                "status": "unknown",
                "progress": None,
                "file_name": None,
                "size_bytes": None,
                "error_message": f"任务 {provider_task_id} 不存在",
            }

        task = self._tasks[provider_task_id]
        step = task["_step"]

        # 模拟状态推进：downloading(50%) -> completed(100%)
        if step == 0:
            task["status"] = "downloading"
            task["progress"] = 50.0
            task["file_name"] = "mock_file.mkv"
            task["size_bytes"] = 2147483648
        elif step >= 1:
            task["status"] = "completed"
            task["progress"] = 100.0
            task["file_name"] = "mock_file.mkv"
            task["size_bytes"] = 2147483648

        task["_step"] = step + 1

        return {
            "provider_task_id": task["provider_task_id"],
            "status": task["status"],
            "progress": task["progress"],
            "file_name": task["file_name"],
            "size_bytes": task["size_bytes"],
            "error_message": task["error_message"],
        }

    async def list_tasks(self) -> list[dict]:
        """列出所有模拟任务"""
        self._call_log.append({"method": "list_tasks"})

        results = []
        for task in self._tasks.values():
            results.append({
                "provider_task_id": task["provider_task_id"],
                "status": task["status"],
                "progress": task["progress"],
                "file_name": task["file_name"],
                "size_bytes": task["size_bytes"],
                "error_message": task["error_message"],
            })
        return results

    async def delete_task(self, provider_task_id: str) -> bool:
        """模拟删除任务"""
        self._call_log.append({
            "method": "delete_task",
            "provider_task_id": provider_task_id,
        })

        if provider_task_id in self._tasks:
            del self._tasks[provider_task_id]
            return True
        return False

    def get_call_log(self) -> list[dict]:
        """获取调用日志（测试辅助）"""
        return self._call_log

    def reset(self):
        """重置状态（测试辅助）"""
        self._tasks.clear()
        self._call_log.clear()
