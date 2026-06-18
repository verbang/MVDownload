# TMDB API 客户端服务

import logging

import httpx

from app.api.errors import AppException, ErrorCode
from app.db.repositories.settings_repository import settings_repository
from app.models.tmdb import MovieCandidate

logger = logging.getLogger(__name__)

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"


class TMDBService:
    """TMDB API 客户端"""

    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    async def _get_token(self) -> str:
        """从 settings 获取 TMDB access token"""
        setting = await settings_repository.get("tmdb_access_token", mask_secrets=False)
        if not setting or not setting.get("value"):
            raise AppException(
                code=ErrorCode.SETTINGS_MISSING_TMDB_TOKEN,
                message="缺少 TMDB Token，请在设置中配置 tmdb_access_token",
                status_code=400,
            )
        return setting["value"]

    async def _get_client(self) -> httpx.AsyncClient:
        """获取或创建 httpx 异步客户端"""
        if self._client is None or self._client.is_closed:
            token = await self._get_token()
            self._client = httpx.AsyncClient(
                base_url=TMDB_BASE_URL,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                },
                timeout=10.0,
            )
        return self._client

    async def close(self) -> None:
        """关闭 HTTP 客户端"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    def _build_poster_url(self, poster_path: str | None) -> str | None:
        """构建海报完整 URL"""
        if poster_path:
            return f"{TMDB_IMAGE_BASE_URL}{poster_path}"
        return None

    def _extract_aliases(self, movie_data: dict) -> list[str]:
        """从 TMDB 电影详情中提取别名（中英文）"""
        aliases: list[str] = []

        # 添加原始标题
        original_title = movie_data.get("original_title", "")
        if original_title:
            aliases.append(original_title)

        # 添加主标题（如果不同于原始标题）
        title = movie_data.get("title", "")
        if title and title != original_title:
            aliases.append(title)

        # 从别名列表中提取
        for alias in movie_data.get("aliases", []):
            if alias not in aliases:
                aliases.append(alias)

        return aliases

    async def search_movies(
        self, query: str, year: int | None = None
    ) -> list[dict]:
        """搜索电影"""
        client = await self._get_client()

        params = {"query": query, "language": "zh-CN"}
        if year:
            params["year"] = year

        try:
            response = await client.get("/search/movie", params=params)
        except httpx.RequestError as e:
            logger.error("TMDB request failed: %s", e)
            raise AppException(
                code=ErrorCode.TMDB_REQUEST_FAILED,
                message=f"TMDB 请求失败: {e}",
                status_code=502,
            )

        if response.status_code == 401:
            raise AppException(
                code=ErrorCode.TMDB_UNAUTHORIZED,
                message="TMDB Token 无效，请检查设置",
                status_code=401,
            )
        if response.status_code == 429:
            raise AppException(
                code=ErrorCode.TMDB_RATE_LIMITED,
                message="TMDB 请求过于频繁，请稍后再试",
                status_code=429,
            )
        if response.status_code != 200:
            raise AppException(
                code=ErrorCode.TMDB_REQUEST_FAILED,
                message=f"TMDB 请求失败: HTTP {response.status_code}",
                status_code=502,
            )

        data = response.json()
        return data.get("results", [])

    async def get_movie_details(self, tmdb_id: int) -> dict:
        """获取电影详情"""
        client = await self._get_client()

        try:
            response = await client.get(f"/movie/{tmdb_id}")
        except httpx.RequestError as e:
            logger.error("TMDB request failed: %s", e)
            raise AppException(
                code=ErrorCode.TMDB_REQUEST_FAILED,
                message=f"TMDB 请求失败: {e}",
                status_code=502,
            )

        if response.status_code == 401:
            raise AppException(
                code=ErrorCode.TMDB_UNAUTHORIZED,
                message="TMDB Token 无效，请检查设置",
                status_code=401,
            )
        if response.status_code == 404:
            raise AppException(
                code=ErrorCode.TMDB_NO_MATCH,
                message=f"未找到 TMDB ID 为 {tmdb_id} 的电影",
                status_code=404,
            )
        if response.status_code != 200:
            raise AppException(
                code=ErrorCode.TMDB_REQUEST_FAILED,
                message=f"TMDB 请求失败: HTTP {response.status_code}",
                status_code=502,
            )

        return response.json()

    def build_candidate_from_search(self, movie_data: dict) -> MovieCandidate:
        """从搜索结果数据构建 MovieCandidate"""
        release_date = movie_data.get("release_date", "")
        year = None
        if release_date and len(release_date) >= 4:
            try:
                year = int(release_date[:4])
            except ValueError:
                pass

        # TMDB API 返回: title=本地化标题, original_title=原始标题
        localized = movie_data.get("title", "")
        original = movie_data.get("original_title", "")

        return MovieCandidate(
            tmdb_id=movie_data["id"],
            title=localized or original,
            original_title=original or localized,
            localized_title=localized,
            year=year,
            poster_url=self._build_poster_url(movie_data.get("poster_path")),
            confidence=0,
            reason="",
        )


# 全局服务实例
tmdb_service = TMDBService()
