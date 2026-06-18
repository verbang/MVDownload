# 搜索编排服务

import asyncio
import logging

from app.api.errors import AppException, ErrorCode
from app.db.repositories.movie_repository import movie_repository
from app.db.repositories.resource_repository import resource_repository
from app.db.repositories.search_repository import search_repository
from app.providers.cili0_provider import Cili0Provider
from app.providers.glotorrents_provider import GloTorrentsProvider
from app.providers.knaben_provider import KnabenProvider
from app.providers.multi_provider import MultiProvider
from app.providers.nyaa_provider import NyaaProvider
from app.providers.torrentz2_provider import Torrentz2Provider
from app.ranking.ranking_engine import rank_resources, rank_to_dict
from app.services.movie_identity_service import movie_identity_service
from app.services.resource_normalizer import normalize_resource
from app.services.search_query_service import (
    MovieCandidate as SQMovieCandidate,
    generate_keywords,
)

logger = logging.getLogger(__name__)


# 所有可用的资源站提供商
AVAILABLE_PROVIDERS = {
    "knaben": {"name": "Knaben", "desc": "综合搜索，速度快", "provider_class": KnabenProvider},
    "torrentz2": {"name": "Torrentz2", "desc": "聚合搜索，资源丰富", "provider_class": Torrentz2Provider},
    "0cili": {"name": "0cili", "desc": "无极磁链，中文资源丰富", "provider_class": Cili0Provider},
    "glotorrents": {"name": "GloTorrents", "desc": "综合搜索", "provider_class": GloTorrentsProvider},
    "nyaa": {"name": "Nyaa", "desc": "动漫/日语资源", "provider_class": NyaaProvider},
}

# 默认启用的资源站
DEFAULT_PROVIDER_KEYS = ["knaben", "torrentz2"]


class SearchOrchestrationService:
    """搜索编排服务：串联 TMDB 识别、关键词生成、资源搜索、资源归一化、评分分组、入库"""

    def __init__(self, provider=None):
        if provider is None:
            # 使用默认多站点聚合搜索
            provider = self._build_provider(DEFAULT_PROVIDER_KEYS)
        self._provider = provider

    @staticmethod
    def _build_provider(keys: list[str]):
        """根据资源站 key 列表构建 Provider"""
        providers = []
        for key in keys:
            if key in AVAILABLE_PROVIDERS:
                providers.append(AVAILABLE_PROVIDERS[key]["provider_class"]())
        if not providers:
            providers = [KnabenProvider()]
        if len(providers) == 1:
            return providers[0]
        return MultiProvider(providers)

    @staticmethod
    def get_available_providers() -> list[dict]:
        """获取所有可用的资源站列表"""
        return [
            {"key": key, "name": info["name"], "desc": info["desc"]}
            for key, info in AVAILABLE_PROVIDERS.items()
        ]

    async def execute_search(
        self,
        query_title: str,
        query_year: int | None = None,
        tmdb_id: int | None = None,
        provider_keys: list[str] | None = None,
    ) -> dict:
        """执行完整搜索流程

        Args:
            query_title: 查询标题
            query_year: 查询年份（可选）
            tmdb_id: 指定 TMDB ID（可选）
            provider_keys: 指定使用的资源站列表（可选，默认使用全部）
            tmdb_id: 指定 TMDB ID（可选，跳过识别步骤直接使用）

        Returns:
            搜索结果字典，包含 session_id, status, movie, keywords, resources

        Raises:
            AppException: TMDB 无匹配时抛出 TMDB_NO_MATCH
        """
        # 0. 根据 provider_keys 选择资源站
        if provider_keys:
            provider = self._build_provider(provider_keys)
        else:
            provider = self._provider

        # 1. 创建搜索会话
        session = await search_repository.create(
            query_title=query_title,
            query_year=query_year,
            status="identifying",
        )
        session_id = session["id"]

        try:
            # 2. TMDB 识别
            if tmdb_id:
                # 直接使用指定的 tmdb_id
                movie_record = await movie_repository.get_by_tmdb_id(tmdb_id)
                if not movie_record:
                    # 如果数据库中没有，需要从 TMDB 获取
                    candidates = await movie_identity_service.identify(
                        query_title, query_year
                    )
                    # 在候选中查找指定的 tmdb_id
                    matched = [c for c in candidates if c.tmdb_id == tmdb_id]
                    if matched:
                        candidate = matched[0]
                    else:
                        # 使用第一个候选
                        candidate = candidates[0]
                    movie_record = await self._save_movie(candidate)
                # movie_record 已经存在
            else:
                # 调用 TMDB 识别
                candidates = await movie_identity_service.identify(
                    query_title, query_year
                )
                # 选择推荐影片（置信度最高的）
                candidate = candidates[0]
                movie_record = await self._save_movie(candidate)

            # 3. 更新会话状态为 generating_keywords
            await search_repository.update_status(
                session_id, status="generating_keywords"
            )

            # 4. 生成关键词
            sq_candidate = SQMovieCandidate(
                tmdb_id=movie_record["tmdb_id"],
                title=movie_record["title"],
                original_title=movie_record.get("original_title"),
                localized_title=movie_record.get("localized_title"),
                year=movie_record.get("year"),
                alternative_titles=[],
            )
            keywords = generate_keywords(sq_candidate)
            logger.info(f"生成关键词: {keywords}")

            # 5. 更新会话状态为 searching
            await search_repository.update_status(
                session_id, status="searching", keywords=keywords
            )

            # 6. 并发搜索资源站
            all_raw_results: list[dict] = []
            search_tasks = [self._safe_search(provider, kw) for kw in keywords]
            results_per_keyword = await asyncio.gather(*search_tasks)

            for kw_results in results_per_keyword:
                all_raw_results.extend(kw_results)

            logger.info(f"资源搜索到 {len(all_raw_results)} 条原始结果")

            # 7. 解析结果（Provider 已返回标准格式，直接使用）
            parsed_results: list[dict] = []
            for raw in all_raw_results:
                try:
                    if hasattr(provider, 'parse_result'):
                        parsed = provider.parse_result(raw)
                    else:
                        # Provider 已返回标准格式（如 KnabenProvider）
                        parsed = raw
                    parsed_results.append(parsed)
                except Exception as e:
                    logger.warning(f"解析结果失败，跳过: {e}")
                    continue

            # 8. 归一化资源（失败的跳过）
            normalized_resources = []
            for parsed in parsed_results:
                try:
                    normalized = normalize_resource(parsed)
                    if normalized is not None:
                        normalized_resources.append(normalized)
                except Exception as e:
                    logger.warning(f"归一化资源失败，跳过: {e}")
                    continue

            # 9. 去重（按 info_hash）
            seen_hashes: set[str] = set()
            unique_resources = []
            for res in normalized_resources:
                if res.info_hash not in seen_hashes:
                    seen_hashes.add(res.info_hash)
                    unique_resources.append(res)

            logger.info(f"去重后剩余 {len(unique_resources)} 条资源")

            # 10. 评分分组
            movie_title = movie_record["title"]
            original_title = movie_record.get("original_title")
            localized_title = movie_record.get("localized_title")
            year = movie_record.get("year")

            primary, possible, rejected = rank_resources(
                unique_resources,
                movie_title=movie_title,
                original_title=original_title,
                localized_title=localized_title,
                year=year,
            )

            # 11. 批量存入 resources 表
            resources_to_save: list[dict] = []
            for ranked in primary + possible + rejected:
                rd = rank_to_dict(ranked)
                rd["session_id"] = session_id
                rd["provider"] = provider.name
                resources_to_save.append(rd)

            await resource_repository.bulk_create(resources_to_save)

            # 12. 更新会话状态为 completed
            await search_repository.update_status(session_id, status="completed")

            # 13. 构建返回结果
            return {
                "session_id": session_id,
                "status": "completed",
                "movie": {
                    "tmdb_id": movie_record["tmdb_id"],
                    "title": movie_record["title"],
                    "localized_title": movie_record.get("localized_title"),
                    "year": movie_record.get("year"),
                },
                "keywords": keywords,
                "resources": {
                    "primary": [rank_to_dict(r) for r in primary],
                    "possible": [rank_to_dict(r) for r in possible],
                },
            }

        except AppException:
            # TMDB 无匹配等业务异常，标记会话失败并重新抛出
            await search_repository.update_status(
                session_id, status="failed", error_message="TMDB 未找到匹配影片"
            )
            raise
        except Exception as e:
            # 未知异常，标记会话失败
            logger.exception(f"搜索编排异常: {e}")
            await search_repository.update_status(
                session_id, status="failed", error_message=str(e)
            )
            raise

    async def get_search_result(self, session_id: str) -> dict:
        """获取搜索结果

        Args:
            session_id: 搜索会话 ID

        Returns:
            搜索结果字典

        Raises:
            AppException: 会话不存在时抛出 DATABASE_ERROR
        """
        session = await search_repository.get_by_id(session_id)
        if not session:
            raise AppException(
                code=ErrorCode.DATABASE_ERROR,
                message=f"搜索会话 {session_id} 不存在",
                status_code=404,
            )

        # 获取关联影片信息
        movie = None
        if session.get("movie_id"):
            movie = await movie_repository.get_by_id(session["movie_id"])

        # 获取资源列表
        primary = await resource_repository.get_by_session(session_id, match_group="primary")
        possible = await resource_repository.get_by_session(session_id, match_group="possible")

        return {
            "session_id": session["id"],
            "query_title": session["query_title"],
            "query_year": session["query_year"],
            "status": session["status"],
            "keywords": session.get("keywords"),
            "error_message": session.get("error_message"),
            "movie": {
                "tmdb_id": movie["tmdb_id"],
                "title": movie["title"],
                "localized_title": movie.get("localized_title"),
                "year": movie.get("year"),
            }
            if movie
            else None,
            "resources": {
                "primary": primary,
                "possible": possible,
            },
            "created_at": session["created_at"],
            "completed_at": session.get("completed_at"),
        }

    async def _save_movie(self, candidate) -> dict:
        """保存影片快照到数据库

        Args:
            candidate: MovieCandidate 对象（来自 movie_identity_service）

        Returns:
            保存后的影片记录
        """
        movie_dict = {
            "tmdb_id": candidate.tmdb_id,
            "title": candidate.title,
            "original_title": getattr(candidate, "original_title", None),
            "localized_title": getattr(candidate, "localized_title", None),
            "year": getattr(candidate, "year", None),
            "poster_url": getattr(candidate, "poster_url", None),
            "overview": None,
            "raw_json": None,
        }
        return await movie_repository.upsert(movie_dict)

    async def _safe_search(self, provider, query: str) -> list[dict]:
        """安全搜索资源站，超时或异常时返回空列表

        Args:
            provider: 资源站提供商
            query: 搜索关键词

        Returns:
            结果列表，失败时返回空列表
        """
        try:
            return await provider.search(query)
        except Exception as e:
            logger.warning(f"[{provider.name}] 搜索超时或失败 (query={query}): {e}")
            return []


# 全局服务实例
search_orchestration_service = SearchOrchestrationService()
