# Torrentz2 资源提供商
# 通过 httpx 访问 Torrentz2 搜索引擎，提取搜索结果并从详情页获取 magnet 链接

import asyncio
import logging
import re
import urllib.parse

import httpx

from app.providers.resource_provider import ResourceProvider

logger = logging.getLogger(__name__)

# Torrentz2 URL 模板
TORRENTZ2_SEARCH_URL = "https://torrentz2.nz/search?q={query}"
TORRENTZ2_DETAIL_URL = "https://torrentz2.nz/torrent/{torrent_id}"

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)


class Torrentz2Provider(ResourceProvider):
    """Torrentz2 资源提供商

    通过 httpx 访问 Torrentz2 搜索引擎：
    1. 搜索页面获取结果列表（标题、详情页链接）
    2. 并发访问详情页提取 magnet 链接、大小、做种数
    """

    name: str = "torrentz2"

    def __init__(self, timeout: float = 20, max_detail_pages: int = 10):
        self.timeout = timeout
        self.max_detail_pages = max_detail_pages

    async def search(self, query: str, timeout: float | None = None) -> list[dict]:
        """搜索 Torrentz2 资源

        Args:
            query: 搜索关键词
            timeout: 请求超时时间（秒）

        Returns:
            标准格式结果列表
        """
        effective_timeout = timeout or self.timeout
        url = TORRENTZ2_SEARCH_URL.format(query=urllib.parse.quote(query))
        results = []

        headers = {"User-Agent": DEFAULT_UA}

        try:
            async with httpx.AsyncClient(
                timeout=effective_timeout, follow_redirects=True, headers=headers
            ) as client:
                # 步骤 1: 搜索页面获取结果列表
                resp = await client.get(url)
                resp.raise_for_status()
                html = resp.text

                # 提取搜索结果: <a href="/torrent/{id}">{title}</a>
                search_results = re.findall(
                    r'<a[^>]*href="/torrent/([a-f0-9]+)"[^>]*>([^<]+)</a>',
                    html,
                )

                if not search_results:
                    logger.info(f"Torrentz2 搜索 '{query}' 无结果")
                    return []

                logger.info(f"Torrentz2 搜索 '{query}' 找到 {len(search_results)} 条结果")

                # 步骤 2: 并发访问详情页提取 magnet
                detail_urls = [
                    TORRENTZ2_DETAIL_URL.format(torrent_id=tid)
                    for tid, _ in search_results[:self.max_detail_pages]
                ]
                titles = {tid: title.strip() for tid, title in search_results}

                # 并发请求详情页
                tasks = [
                    self._fetch_detail(client, url, titles.get(url.split("/")[-1], ""))
                    for url in detail_urls
                ]
                detail_results = await asyncio.gather(*tasks, return_exceptions=True)

                for detail in detail_results:
                    if isinstance(detail, dict) and detail.get("magnet_uri"):
                        results.append(detail)

            logger.info(f"Torrentz2 搜索 '{query}' 成功提取 {len(results)} 条结果")

        except httpx.TimeoutException:
            logger.warning(f"Torrentz2 搜索超时: {query}")
        except httpx.HTTPStatusError as e:
            logger.warning(f"Torrentz2 HTTP 错误: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Torrentz2 搜索失败: {type(e).__name__}: {e}")

        return results

    async def _fetch_detail(
        self, client: httpx.AsyncClient, url: str, fallback_title: str
    ) -> dict | None:
        """访问详情页提取 magnet 和元数据

        Args:
            client: HTTP 客户端
            url: 详情页 URL
            fallback_title: 备用标题

        Returns:
            标准格式结果字典，失败返回 None
        """
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            html = resp.text

            # 提取 magnet
            magnet_match = re.search(
                r'magnet:\?xt=urn:btih:([a-fA-F0-9]{40})[^"<&\s]*', html
            )
            if not magnet_match:
                return None

            info_hash = magnet_match.group(1).lower()
            full_magnet = magnet_match.group(0)

            # 提取 dn 参数
            dn_match = re.search(r'dn=([^&"]+)', full_magnet)
            title = urllib.parse.unquote(dn_match.group(1)) if dn_match else fallback_title

            # 提取大小 (格式: "2.87 GB" 或 "2870 MB")
            size_match = re.search(r'(\d+\.?\d*)\s*(GB|MB|TB|KB)', html, re.IGNORECASE)
            size_bytes = None
            if size_match:
                number = float(size_match.group(1))
                unit = size_match.group(2).upper()
                multipliers = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
                size_bytes = int(number * multipliers.get(unit, 1))

            # 提取做种/下载数 (格式: "399 / 285")
            peer_match = re.search(r'(\d+)\s*/\s*(\d+)', html)
            seeders = int(peer_match.group(1)) if peer_match else None
            leechers = int(peer_match.group(2)) if peer_match else None

            return {
                "provider": self.name,
                "title": title,
                "magnet_uri": full_magnet,
                "info_hash": info_hash,
                "size_bytes": size_bytes,
                "seeders": seeders,
                "leechers": leechers,
                "detail_url": url,
                "raw": {},
            }

        except Exception as e:
            logger.debug(f"Torrentz2 详情页获取失败 {url}: {e}")
            return None

    def parse_result(self, raw: dict) -> dict:
        """解析结果（Torrentz2Provider 已返回标准格式，直接透传）"""
        return raw
