# Knaben 资源提供商
# 通过 httpx 直接访问 Knaben 搜索引擎，提取 magnet 链接

import logging
import re
import urllib.parse

import httpx

from app.providers.resource_provider import ResourceProvider

logger = logging.getLogger(__name__)

# Knaben 搜索 URL 模板
KNABEN_SEARCH_URL = "https://knaben.eu/search?q={query}"

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)


class KnabenProvider(ResourceProvider):
    """Knaben 资源提供商

    通过 httpx 直接访问 Knaben 搜索引擎，提取 magnet 链接、标题、大小等信息。
    无需 Playwright，速度快，可靠性高。
    """

    name: str = "knaben"

    def __init__(self, timeout: float = 20):
        self.timeout = timeout

    async def search(self, query: str, timeout: float | None = None) -> list[dict]:
        """搜索 Knaben 资源

        Args:
            query: 搜索关键词
            timeout: 请求超时时间（秒）

        Returns:
            标准格式结果列表
        """
        effective_timeout = timeout or self.timeout
        url = KNABEN_SEARCH_URL.format(query=urllib.parse.quote(query))
        results = []

        headers = {"User-Agent": DEFAULT_UA}

        try:
            async with httpx.AsyncClient(
                timeout=effective_timeout, follow_redirects=True, headers=headers
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                html = resp.text

            # 提取所有 magnet 链接
            magnet_pattern = r'magnet:\?xt=urn:btih:([a-fA-F0-9]{40}|[a-fA-F0-9]{32})[^"<&\s]*'
            magnets = re.findall(magnet_pattern, html)

            # 提取表格行数据（每行对应一个搜索结果）
            # Knaben 的表格结构: <tr><td>分类</td><td>标题</td><td>大小</td><td>日期</td><td>做种</td>...
            row_pattern = r'<tr[^>]*>(.*?)</tr>'
            rows = re.findall(row_pattern, html, re.DOTALL)

            seen_hashes = set()
            for row in rows:
                # 提取 magnet
                magnet_match = re.search(r'magnet:\?xt=urn:btih:([a-fA-F0-9]{40})', row)
                if not magnet_match:
                    continue

                info_hash = magnet_match.group(1).lower()
                if info_hash in seen_hashes:
                    continue
                seen_hashes.add(info_hash)

                # 从 dn 参数提取标题
                dn_match = re.search(r'dn=([^&"]+)', row)
                title = urllib.parse.unquote(dn_match.group(1)) if dn_match else ""

                # 提取详情链接（knaben.xyz 的详情页链接）
                detail_url = None
                detail_match = re.search(r'<a[^>]+href="(https?://knaben\.xyz/[^"]+)"[^>]*>[^<]*</a>', row, re.IGNORECASE)
                if detail_match:
                    detail_url = detail_match.group(1)

                # 提取大小
                size_match = re.search(r'(\d+\.?\d*)\s*(GB|MB|TB|KB)', row, re.IGNORECASE)
                size_bytes = None
                if size_match:
                    number = float(size_match.group(1))
                    unit = size_match.group(2).upper()
                    multipliers = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
                    size_bytes = int(number * multipliers.get(unit, 1))

                # 提取做种数
                cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.DOTALL)
                seeders = None
                leechers = None
                if len(cells) >= 5:
                    # 做种数通常在第5列
                    seed_text = re.sub(r'<[^>]+>', '', cells[4]).strip()
                    try:
                        seeders = int(seed_text)
                    except (ValueError, TypeError):
                        pass
                    # 下载数通常在第6列
                    if len(cells) >= 6:
                        leech_text = re.sub(r'<[^>]+>', '', cells[5]).strip()
                        try:
                            leechers = int(leech_text)
                        except (ValueError, TypeError):
                            pass

                full_magnet = f"magnet:?xt=urn:btih:{info_hash}"
                if dn_match:
                    full_magnet += f"&dn={urllib.parse.quote(title)}"

                results.append({
                    "provider": self.name,
                    "title": title,
                    "magnet_uri": full_magnet,
                    "info_hash": info_hash,
                    "size_bytes": size_bytes,
                    "seeders": seeders,
                    "leechers": leechers,
                    "detail_url": detail_url,
                    "raw": {},
                })

            logger.info(f"Knaben 搜索 '{query}' 返回 {len(results)} 条结果")

        except httpx.TimeoutException:
            logger.warning(f"Knaben 搜索超时: {query}")
        except httpx.HTTPStatusError as e:
            logger.warning(f"Knaben HTTP 错误: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Knaben 搜索失败: {type(e).__name__}: {e}")

        return results

    def parse_result(self, raw: dict) -> dict:
        """解析结果（KnabenProvider 已返回标准格式，直接透传）"""
        return raw
