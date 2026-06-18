# Nyaa 资源提供商
# 通过 Playwright 浏览器自动化访问 Nyaa 搜索引擎（动漫/日语资源）

import logging
import re
import urllib.parse

from app.providers.resource_provider import ResourceProvider

logger = logging.getLogger(__name__)

NYAA_SEARCH_URL = "https://nyaa.si/?f=0&c=0_0&q={query}"


class NyaaProvider(ResourceProvider):
    """Nyaa 资源提供商

    通过 Playwright 浏览器自动化访问 Nyaa（动漫资源站），提取 magnet 链接。
    适合搜索动漫、日语相关资源。
    """

    name: str = "nyaa"

    def __init__(self, timeout: float = 20):
        self.timeout = timeout

    async def search(self, query: str, timeout: float | None = None) -> list[dict]:
        """搜索 Nyaa 资源"""
        effective_timeout = timeout or self.timeout
        url = NYAA_SEARCH_URL.format(query=urllib.parse.quote(query))
        results = []

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.error("playwright 未安装，无法使用 NyaaProvider")
            return []

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                await page.goto(url, timeout=int(effective_timeout * 1000))
                await page.wait_for_timeout(3000)

                # 提取搜索结果
                raw_results = await page.evaluate('''() => {
                    const rows = document.querySelectorAll('table.torrent-list tbody tr');
                    return Array.from(rows).map(row => {
                        const cells = row.querySelectorAll('td');
                        const titleLink = row.querySelector('td:nth-child(2) a:not(.comments)');
                        const magnetLink = row.querySelector('a[href*="magnet"]');
                        return {
                            title: titleLink ? titleLink.textContent.trim() : '',
                            magnet: magnetLink ? magnetLink.href : '',
                            category: cells[0] ? cells[0].textContent.trim() : '',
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

                logger.info(f"Nyaa 搜索 '{query}' 返回 {len(results)} 条结果")

        except Exception as e:
            logger.error(f"Nyaa 搜索失败: {type(e).__name__}: {e}")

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
        match = re.match(r"([\d.]+)\s*(GiB|MiB|TiB|KiB|GB|MB|TB|KB)", size_str, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            unit = match.group(2).upper()
            units = {"KIB": 1024, "MIB": 1024**2, "GIB": 1024**3, "TIB": 1024**4,
                     "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
            return int(number * units.get(unit, 1))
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
