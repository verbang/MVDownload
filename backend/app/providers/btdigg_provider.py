# BTDigg 资源提供商实现

import re
from typing import List

import httpx

from app.core.config import settings
from app.providers.resource_provider import ResourceProvider


class BTDiggProvider(ResourceProvider):
    """BTDigg 资源提供商

    通过 BTDigg API 搜索种子资源，支持超时控制和错误处理。
    """

    name: str = "btdigg"

    def __init__(self, base_url: str | None = None, timeout: float | None = None):
        """初始化 BTDigg 提供商

        Args:
            base_url: BTDigg API 基础地址，默认从配置读取
            timeout: 请求超时时间（秒），默认从配置读取
        """
        self.base_url = base_url or settings.BTDIGG_BASE_URL
        self.timeout = timeout or settings.BTDIGG_TIMEOUT_SECONDS

    async def search(self, query: str, timeout: float | None = None) -> List[dict]:
        """搜索 BTDigg 资源

        Args:
            query: 搜索关键词
            timeout: 请求超时时间（秒），为 None 时使用默认值

        Returns:
            原始结果列表

        Raises:
            httpx.TimeoutException: 请求超时
            httpx.HTTPStatusError: HTTP 错误
            ValueError: 响应解析失败
        """
        effective_timeout = timeout if timeout is not None else self.timeout

        # 构建搜索 URL
        search_url = f"{self.base_url}/search"
        params = {
            "q": query,
            "fmt": "json",
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(
                search_url,
                params=params,
                timeout=effective_timeout,
                follow_redirects=True,
            )
            response.raise_for_status()

        # 解析响应
        try:
            data = response.json()
        except Exception as e:
            raise ValueError(f"BTDigg 响应解析失败: {e}") from e

        # 提取结果列表
        results = data.get("result", [])
        if not isinstance(results, list):
            return []

        return results

    def parse_result(self, raw: dict) -> dict:
        """解析 BTDigg 原始结果为标准格式

        Args:
            raw: BTDigg 原始结果字典

        Returns:
            标准化结果字典
        """
        title = raw.get("title", "")
        magnet_uri = raw.get("magnet", "")

        # 如果没有 magnet 字段，尝试从其他字段构建
        if not magnet_uri and raw.get("info_hash"):
            magnet_uri = self._build_magnet_from_hash(raw["info_hash"], title)

        # 提取 info_hash
        info_hash = self._extract_info_hash(magnet_uri)
        if not info_hash and raw.get("info_hash"):
            info_hash = raw["info_hash"]

        # 解析文件大小
        size_bytes = self._parse_size(raw.get("size", raw.get("file_size")))

        # 解析做种数和下载数
        seeders = self._parse_int(raw.get("seeders", raw.get("peers")))
        leechers = self._parse_int(raw.get("leechers"))

        # 提取详情链接
        detail_url = raw.get("url", raw.get("page"))

        # 构建标准结果
        result = {
            "provider": self.name,
            "title": title,
            "magnet_uri": magnet_uri,
            "info_hash": info_hash,
            "size_bytes": size_bytes,
            "seeders": seeders,
            "leechers": leechers,
            "published_at": raw.get("pubdate", raw.get("date")),
            "detail_url": detail_url,
            "raw": raw,
        }

        return result

    def _extract_info_hash(self, magnet_uri: str) -> str | None:
        """从 magnet URI 提取 info_hash

        Args:
            magnet_uri: magnet 链接

        Returns:
            info_hash 或 None
        """
        if not magnet_uri:
            return None

        # 匹配 magnet:?xt=urn:btih:HASH 格式
        match = re.search(r"urn:btih:([a-fA-F0-9]{40}|[a-fA-F0-9]{32})", magnet_uri)
        if match:
            return match.group(1).lower()

        return None

    def _build_magnet_from_hash(self, info_hash: str, title: str) -> str:
        """从 info_hash 构建 magnet URI

        Args:
            info_hash: 信息哈希
            title: 资源标题

        Returns:
            magnet URI
        """
        # 清理标题用于显示名称
        display_name = re.sub(r"[^a-zA-Z0-9\s.-]", "", title)
        display_name = re.sub(r"\s+", ".", display_name.strip())

        return f"magnet:?xt=urn:btih:{info_hash}&dn={display_name}"

    def _parse_size(self, size_value) -> int | None:
        """解析文件大小

        支持多种格式：
        - 纯数字（字节）
        - 带单位的字符串（如 "1.5 GB", "500 MB"）

        Args:
            size_value: 大小值

        Returns:
            字节数或 None
        """
        if size_value is None:
            return None

        # 如果是数字，直接返回
        if isinstance(size_value, (int, float)):
            return int(size_value)

        # 如果是字符串，尝试解析
        if isinstance(size_value, str):
            size_value = size_value.strip()

            # 纯数字
            if size_value.isdigit():
                return int(size_value)

            # 带单位的字符串
            units = {
                "b": 1,
                "kb": 1024,
                "mb": 1024**2,
                "gb": 1024**3,
                "tb": 1024**4,
            }

            match = re.match(r"([\d.]+)\s*(b|kb|mb|gb|tb)", size_value.lower())
            if match:
                number = float(match.group(1))
                unit = match.group(2)
                return int(number * units.get(unit, 1))

        return None

    def _parse_int(self, value) -> int | None:
        """安全解析整数

        Args:
            value: 待解析的值

        Returns:
            整数或 None
        """
        if value is None:
            return None

        try:
            return int(value)
        except (ValueError, TypeError):
            return None
