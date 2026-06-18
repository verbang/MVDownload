# 影片识别服务

import logging
from difflib import SequenceMatcher

from app.api.errors import AppException, ErrorCode
from app.models.tmdb import MovieCandidate
from app.services.tmdb_service import TMDBService

logger = logging.getLogger(__name__)


class MovieIdentityService:
    """影片识别服务"""

    def __init__(self, tmdb_service: TMDBService | None = None):
        self._tmdb_service = tmdb_service or TMDBService()

    @staticmethod
    def _calculate_confidence(query: str, candidate_title: str) -> int:
        """计算匹配置信度（0-100）

        规则：
        - 完全匹配标题：100
        - 包含匹配：80
        - 模糊匹配（相似度 >= 0.6）：50
        - 低相似度：0
        """
        query_lower = query.strip().lower()
        title_lower = candidate_title.strip().lower()

        if not query_lower or not title_lower:
            return 0

        # 完全匹配
        if query_lower == title_lower:
            return 100

        # 包含匹配（双向）
        if query_lower in title_lower or title_lower in query_lower:
            return 80

        # 模糊匹配
        ratio = SequenceMatcher(None, query_lower, title_lower).ratio()
        if ratio >= 0.6:
            return 50

        return 0

    def _build_reason(
        self, query: str, year: int | None, candidate: MovieCandidate
    ) -> str:
        """构建匹配理由"""
        reasons: list[str] = []

        if candidate.confidence == 100:
            reasons.append("标题完全匹配")
        elif candidate.confidence == 80:
            reasons.append("标题部分匹配")
        elif candidate.confidence == 50:
            reasons.append("标题模糊匹配")

        if year and candidate.year:
            if candidate.year == year:
                reasons.append("年份一致")
            else:
                reasons.append(f"年份不一致（查询 {year}，实际 {candidate.year}）")

        if candidate.localized_title and query.strip().lower() != candidate.title.strip().lower():
            reasons.append(f"中文名「{candidate.localized_title}」，原名「{candidate.title}」")

        return "，".join(reasons) if reasons else "匹配度较低"

    async def identify(self, title: str, year: int | None = None) -> list[MovieCandidate]:
        """识别影片，返回候选列表

        Args:
            title: 影片名称
            year: 年份（可选）

        Returns:
            按置信度降序排列的候选列表
        """
        search_results = await self._tmdb_service.search_movies(title, year)

        if not search_results:
            raise AppException(
                code=ErrorCode.TMDB_NO_MATCH,
                message=f"未找到与「{title}」匹配的影片",
                status_code=404,
            )

        candidates: list[MovieCandidate] = []

        for movie_data in search_results:
            candidate = self._tmdb_service.build_candidate_from_search(movie_data)

            # 对所有候选标题计算置信度，取最高分
            all_titles = [
                candidate.title,
                candidate.localized_title or "",
            ]
            # 去重并过滤空字符串
            unique_titles = list(set(t for t in all_titles if t.strip()))

            max_confidence = 0
            for t in unique_titles:
                confidence = self._calculate_confidence(title, t)
                if confidence > max_confidence:
                    max_confidence = confidence

            candidate.confidence = max_confidence
            candidate.reason = self._build_reason(title, year, candidate)

            # 返回所有候选，置信度为 0 的排在最后
            candidates.append(candidate)

        # 按置信度降序排列
        candidates.sort(key=lambda c: c.confidence, reverse=True)

        if not candidates:
            raise AppException(
                code=ErrorCode.TMDB_NO_MATCH,
                message=f"未找到与「{title}」匹配的影片",
                status_code=404,
            )

        return candidates


# 全局服务实例
movie_identity_service = MovieIdentityService()
