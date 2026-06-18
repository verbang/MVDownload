# GloTorrents 资源提供商
# 通过 Playwright 浏览器自动化访问 GloTorrents 搜索引擎

import logging
import re
import urllib.parse

from app.providers.resource_provider import ResourceProvider

logger = logging.getLogger(__name__)

GLOTORRENTS_SEARCH_URL = "https://glodls.to/search_results.php?search={query}"


class GloTorrentsProvider(ResourceProvider):
    """GloTorrents 资源提供商

    通过 Playwright 浏览器自动化访问 GloTorrents，提取 magnet 链接。
    """

    name: str = "glotorrents"

    def __init__(self, timeout: float = 20):
        self.timeout = timeout

    async def search(self, query: str, timeout: float | None = None) -> list[dict]:
        """搜索 GloTorrents 资源"""
        effective_timeout = timeout or self.timeout
        url = GLOTORRENTS_SEARCH_URL.format(query=urllib.parse.quote(query))
        results = []

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.error("playwright 未安装，无法使用 GloTorrentsProvider")
            return []

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                await page.goto(url, timeout=int(effective_timeout * 1000))
                await page.wait_for_timeout(3000)

                # 提取搜索结果
                raw_results = await page.evaluate('''() => {
                    const rows = document.querySelectorAll('table tr');
                    return Array.from(rows).map(row => {
                        const cells = row.querySelectorAll('td');
                        const magnetLink = row.querySelector('a[href*="magnet"]');
                        const titleLink = row.querySelector('a[href*="torrent"]');
                        return {
                            title: titleLink ? titleLink.textContent.trim() : '',
                            magnet: magnetLink ? magnetLink.href : '',
                            size: cells[3] ? cells[3].textContent.trim() : '',
                            seeds: cells[5] ? cells[5].textContent.trim() : '',
                            leechers: cells[6] ? cells[6].textContent.trim() : '',
                        };
                    }).filter(r => r.magnet && r.magnet.startsWith('magnet:'));
                }''')

                await browser.close()

                seen_hashes = set()
                for item in raw_results:
                    info_hash = self._extract_info_hash(item.get("magnet", ""))
                    if not info_hash or info_hash in seen_hashes:
                        continue
                    seen_hashes.add(info_hash)

                    title = self._extract_dn(item.get("magnet", "")) or item.get("title", "")
                    size_bytes = self._parse_size(item.get("size", ""))
                    seeders = self._parse_int(item.get("seeds", ""))
                    leechers = self._parse_int(item.get("leechers", ""))

                    results.append({
                        "provider": self.name,
                        "title": title,
                        "magnet_uri": item["magnet"],
                        "info_hash": info_hash,
                        "size_bytes": size_bytes,
                        "seeders": seeders,
                        "leechers": leechers,
                        "detail_url": None,
                        "raw": item,
                    })

                logger.info(f"GloTorrents 搜索 '{query}' 返回 {len(results)} 条结果")

        except Exception as e:
            logger.error(f"GloTorrents 搜索失败: {type(e).__name__}: {e}")

        return results

    def _extract_info_hash(self, magnet_uri: str) -> str | None:
        match = re.search(r"urn:btih:([a-fA-F0-9]{40})", magnet_uri)
        return match.group(1).lower() if match else None

    def _extract_dn(self, magnet_uri: str) -> str:
        match = re.search(r"dn=([^&]+)", magnet_uri)
        return urllib.parse.unquote(match.group(1)) if match else ""

    def _parse_size(self, size_str: str) -> int | None:
        if not size_str:
            return None
        match = re.match(r"([\d.]+)\s*(GB|MB|TB|KB)", size_str, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            unit = match.group(2).upper()
            return int(number * {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}.get(unit, 1))
        return None

    def _parse_int(self, value: str) -> int | None:
        if not value:
            return None
        try:
            return int(value.strip())
        except (ValueError, TypeError):
            return None

    def parse_result(self, raw: dict) -> dict:
        return raw
