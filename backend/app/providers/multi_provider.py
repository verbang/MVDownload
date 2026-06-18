# 多资源站聚合搜索
# 并发搜索多个资源站，合并去重结果

import asyncio
import logging

from app.providers.resource_provider import ResourceProvider

logger = logging.getLogger(__name__)


class MultiProvider(ResourceProvider):
    """多资源站聚合搜索

    并发搜索多个资源站，合并结果并按 info_hash 去重。
    单个站点失败不影响其他站点的结果。
    """

    name: str = "multi"

    def __init__(self, providers: list[ResourceProvider], timeout: float = 30):
        self._providers = providers
        self.timeout = timeout

    async def search(self, query: str, timeout: float | None = None) -> list[dict]:
        """并发搜索所有资源站，合并去重结果

        Args:
            query: 搜索关键词
            timeout: 请求超时时间（秒）

        Returns:
            去重后的标准格式结果列表
        """
        effective_timeout = timeout or self.timeout

        # 并发搜索所有站点
        tasks = [
            self._safe_search(provider, query, effective_timeout)
            for provider in self._providers
        ]
        all_results = await asyncio.gather(*tasks)

        # 合并去重
        seen_hashes: set[str] = set()
        merged: list[dict] = []

        for results in all_results:
            for item in results:
                info_hash = item.get("info_hash")
                if info_hash and info_hash not in seen_hashes:
                    seen_hashes.add(info_hash)
                    merged.append(item)

        logger.info(
            f"多站点搜索 '{query}' 合并 {len(merged)} 条结果 "
            f"(来自 {len(self._providers)} 个站点)"
        )

        return merged

    async def _safe_search(
        self, provider: ResourceProvider, query: str, timeout: float
    ) -> list[dict]:
        """安全搜索单个站点，异常时返回空列表"""
        try:
            results = await provider.search(query, timeout=timeout)
            logger.info(f"[{provider.name}] 搜索 '{query}' 返回 {len(results)} 条")
            return results
        except Exception as e:
            logger.warning(f"[{provider.name}] 搜索失败: {type(e).__name__}: {e}")
            return []

    def parse_result(self, raw: dict) -> dict:
        """解析结果（MultiProvider 已返回标准格式，直接透传）"""
        return raw
