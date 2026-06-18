# 0cili (无极磁链) 资源提供商
# 通过 Playwright 浏览器自动化访问 0cili 搜索引擎

import asyncio
import logging
import re
import urllib.parse

from app.providers.resource_provider import ResourceProvider

logger = logging.getLogger(__name__)

CILI0_SEARCH_URL = "https://0cili.com/search?q={query}"
CILI0_BASE_URL = "https://0cili.com"


class Cili0Provider(ResourceProvider):
    """0cili (无极磁链) 资源提供商

    通过 Playwright 浏览器自动化访问 0cili：
    1. 搜索页面获取结果列表（标题、详情页链接）
    2. 并发访问详情页提取 magnet 链接、大小等信息
    """

    name: str = "0cili"

    def __init__(self, timeout: float = 20, max_detail_pages: int = 10):
        self.timeout = timeout
        self.max_detail_pages = max_detail_pages

    async def search(self, query: str, timeout: float | None = None) -> list[dict]:
        """搜索 0cili 资源"""
        effective_timeout = timeout or self.timeout
        url = CILI0_SEARCH_URL.format(query=urllib.parse.quote(query))
        results = []

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.error("playwright 未安装，无法使用 Cili0Provider")
            return []

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                # 步骤 1: 搜索页面
                await page.goto(url, timeout=int(effective_timeout * 1000))
                await page.wait_for_timeout(3000)

                html = await page.content()

                # 提取搜索结果: <a href="/!xxxx"><b>Title</b>...</a>
                search_results = re.findall(
                    r'href=\"(/[^\"]+)\"[^>]*>\s*<b>([^<]+)</b>',
                    html,
                )

                if not search_results:
                    logger.info(f"0cili 搜索 '{query}' 无结果")
                    await browser.close()
                    return []

                logger.info(f"0cili 搜索 '{query}' 找到 {len(search_results)} 条结果")

                # 步骤 2: 并发访问详情页
                detail_urls = [
                    f"{CILI0_BASE_URL}{path}"
                    for path, _ in search_results[:self.max_detail_pages]
                ]
                titles = {path: title.strip() for path, title in search_results}

                tasks = [
                    self._fetch_detail(page, url, titles.get(url.split("/")[-1], ""))
                    for url in detail_urls
                ]
                detail_results = await asyncio.gather(*tasks, return_exceptions=True)

                await browser.close()

                for detail in detail_results:
                    if isinstance(detail, dict) and detail.get("magnet_uri"):
                        results.append(detail)

            logger.info(f"0cili 搜索 '{query}' 成功提取 {len(results)} 条结果")

        except Exception as e:
            logger.error(f"0cili 搜索失败: {type(e).__name__}: {e}")

        return results

    async def _fetch_detail(self, page, url: str, fallback_title: str) -> dict | None:
        """访问详情页提取 magnet 和元数据"""
        try:
            await page.goto(url, timeout=15000)
            await page.wait_for_timeout(2000)

            html = await page.content()

            # 提取 magnet
            magnet_match = re.search(
                r'magnet:\?xt=urn:btih:([a-fA-F0-9]{40})[^"<&\s]*', html
            )
            if not magnet_match:
                return None

            info_hash = magnet_match.group(1).lower()
            full_magnet = f"magnet:?xt=urn:btih:{info_hash}"

            # 提取 dn 参数
            dn_match = re.search(r'dn=([^&"]+)', full_magnet)
            title = urllib.parse.unquote(dn_match.group(1)) if dn_match else ""

            # 从页面提取标题（如果 dn 没有）
            if not title:
                title_match = re.search(r'<h[1-4][^>]*>([^<]+)</h[1-4]>', html)
                title = title_match.group(1).strip() if title_match else fallback_title

            # 提取大小
            size_match = re.search(r'(\d+\.?\d*)\s*(GB|MB|TB|KB)', html, re.IGNORECASE)
            size_bytes = None
            if size_match:
                number = float(size_match.group(1))
                unit = size_match.group(2).upper()
                multipliers = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
                size_bytes = int(number * multipliers.get(unit, 1))

            # 从 magnet dn 构建完整 magnet
            if title:
                full_magnet = f"magnet:?xt=urn:btih:{info_hash}&dn={urllib.parse.quote(title)}"

            return {
                "provider": self.name,
                "title": title,
                "magnet_uri": full_magnet,
                "info_hash": info_hash,
                "size_bytes": size_bytes,
                "seeders": None,
                "leechers": None,
                "detail_url": url,
                "raw": {},
            }

        except Exception as e:
            logger.debug(f"0cili 详情页获取失败 {url}: {e}")
            return None

    def parse_result(self, raw: dict) -> dict:
        return raw
