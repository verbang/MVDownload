# 真实 115 下载客户端

import logging
from typing import Optional

import httpx

from app.providers.offline_download_client import OfflineDownloadClient

logger = logging.getLogger(__name__)

# 115 API 端点（经探针验证可用）
API_USER_INFO = "https://my.115.com/?ct=ajax&ac=get_user_aq"
API_OFFLINE_SPACE = "https://115.com/?ct=offline&ac=space"
API_ADD_TASK = "https://115.com/web/lixian/?ct=lixian&ac=add_task_url"
API_TASK_LIST = "https://115.com/web/lixian/?ct=lixian&ac=task_lists"

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)

# 任务状态映射（基于 115 API 实际返回值）
STATUS_MAP = {
    2: "completed",    # 下载成功 (display_status: finished)
    1: "downloading",  # 下载中/等待中 (display_status: waiting)
    0: "completed",    # 已完成
    -1: "failed",      # 下载失败 (display_status: failed)
}


class Client115(OfflineDownloadClient):
    """真实 115 离线下载客户端

    通过 115 离线下载 API 实现磁力链接离线下载。
    """

    def __init__(self, cookie: str | None = None, timeout: float = 30):
        self._cookie = cookie
        self._timeout = timeout
        self._sign: str | None = None
        self._sign_time: int | None = None

    def _get_headers(self) -> dict:
        """获取请求头"""
        return {
            "User-Agent": DEFAULT_UA,
            "Cookie": self._cookie or "",
        }

    async def verify_cookie(self) -> dict:
        """验证 Cookie 有效性

        Returns:
            {"valid": bool, "user_id": str, "error": str}
        """
        result = {"valid": False, "user_id": None, "error": None}

        if not self._cookie:
            result["error"] = "未配置 115 Cookie"
            return result

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                resp = await client.get(
                    API_USER_INFO,
                    headers=self._get_headers(),
                    timeout=self._timeout,
                )
                data = resp.json()

                if data.get("state") is True or data.get("errno") == 0:
                    result["valid"] = True
                    user_data = data.get("data") or data
                    result["user_id"] = user_data.get("uid")
                else:
                    result["error"] = data.get("error") or str(data)
        except Exception as e:
            result["error"] = f"{type(e).__name__}: {e}"

        return result

    async def _ensure_sign(self) -> tuple[str | None, int | None]:
        """获取离线下载签名（sign 和 time）

        如果已有缓存则直接返回，否则从 API 获取。
        """
        if self._sign and self._sign_time:
            return self._sign, self._sign_time

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                resp = await client.get(
                    API_OFFLINE_SPACE,
                    headers=self._get_headers(),
                    timeout=self._timeout,
                )
                data = resp.json()

                if data.get("state") is True:
                    self._sign = data.get("sign")
                    self._sign_time = data.get("time")
                    return self._sign, self._sign_time
        except Exception as e:
            logger.warning(f"获取离线空间签名失败: {e}")

        return None, None

    async def add_magnet(self, magnet_uri: str, save_dir: Optional[str] = None) -> dict:
        """添加离线下载任务

        Args:
            magnet_uri: magnet 链接
            save_dir: 保存目录（115 离线下载不支持指定目录，忽略此参数）

        Returns:
            {"provider_task_id": str, "status": str}

        Raises:
            RuntimeError: Cookie 无效或添加失败
        """
        if not self._cookie:
            raise RuntimeError("未配置 115 Cookie")

        sign, time_val = await self._ensure_sign()
        if not sign or not time_val:
            raise RuntimeError("无法获取离线空间签名，请检查 Cookie 是否有效")

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                resp = await client.post(
                    API_ADD_TASK,
                    headers=self._get_headers(),
                    data={"url": magnet_uri, "sign": sign, "time": time_val},
                    timeout=self._timeout,
                )
                data = resp.json()

                if data.get("state") is True:
                    info_hash = data.get("info_hash", "")
                    return {
                        "provider_task_id": info_hash,
                        "status": "submitted",
                    }
                elif data.get("errcode") == 10008:
                    # 任务已存在
                    info_hash = data.get("info_hash", "")
                    return {
                        "provider_task_id": info_hash,
                        "status": "submitted",
                    }
                else:
                    error_msg = data.get("error_msg") or data.get("error") or str(data)
                    raise RuntimeError(f"添加任务失败: {error_msg}")
        except httpx.TimeoutException:
            raise RuntimeError("添加任务超时，请检查网络连接")
        except httpx.ConnectError:
            raise RuntimeError("连接 115 服务失败，请检查网络")
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"添加任务异常: {type(e).__name__}: {e}")

    async def get_task(self, provider_task_id: str) -> dict:
        """查询单个任务状态

        通过 info_hash 在任务列表中查找匹配的任务。

        Args:
            provider_task_id: info_hash

        Returns:
            {
                "provider_task_id": str,
                "status": str,
                "progress": float,
                "file_name": str | None,
                "size_bytes": int | None,
                "error_message": str | None,
            }
        """
        tasks = await self.list_tasks()

        for task in tasks:
            if task["provider_task_id"] == provider_task_id:
                return task

        # 未找到任务
        return {
            "provider_task_id": provider_task_id,
            "status": "unknown",
            "progress": 0,
            "file_name": None,
            "size_bytes": None,
            "error_message": "任务未找到",
        }

    async def list_tasks(self) -> list[dict]:
        """列出所有离线任务

        Returns:
            任务列表，每个任务包含:
            - provider_task_id: info_hash
            - status: 状态字符串
            - progress: 进度百分比 (0-100)
            - file_name: 文件名
            - size_bytes: 文件大小
            - error_message: 错误信息
        """
        if not self._cookie:
            raise RuntimeError("未配置 115 Cookie")

        all_tasks = []
        page = 1

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                while True:
                    resp = await client.post(
                        API_TASK_LIST,
                        headers=self._get_headers(),
                        data={"page": page},
                        timeout=self._timeout,
                    )
                    data = resp.json()

                    tasks = data.get("tasks", [])
                    if not tasks:
                        break

                    for task in tasks:
                        status_code = task.get("status", -1)
                        status = STATUS_MAP.get(status_code, "unknown")

                        all_tasks.append({
                            "provider_task_id": task.get("info_hash", ""),
                            "status": status,
                            "progress": task.get("percentDone", 0),
                            "file_name": task.get("name"),
                            "size_bytes": task.get("size", 0) or None,
                            "error_message": task.get("status_text") if status == "failed" else None,
                        })

                    page_count = data.get("page_count", 1)
                    if page >= page_count:
                        break
                    page += 1

        except Exception as e:
            logger.error(f"查询任务列表失败: {e}")
            raise RuntimeError(f"查询任务列表失败: {type(e).__name__}: {e}")

        return all_tasks

    async def delete_task(self, provider_task_id: str) -> bool:
        """删除离线任务（暂未实现）

        Args:
            provider_task_id: info_hash

        Returns:
            False（暂未实现删除接口）
        """
        logger.warning(f"115 离线任务删除功能暂未实现: {provider_task_id}")
        return False
