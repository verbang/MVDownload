# 评分引擎

from __future__ import annotations

import json
from dataclasses import dataclass, field

from app.ranking.health_score import calculate_health_score
from app.ranking.match_score import calculate_match_score
from app.ranking.quality_score import calculate_quality_score
from app.ranking.subtitle_audio_score import calculate_subtitle_audio_score
from app.services.resource_normalizer import NormalizedResource


# 评分权重
SCORE_WEIGHTS = {
    "match": 0.30,
    "quality": 0.30,
    "subtitle_audio": 0.20,
    "health": 0.10,
    "provider": 0.10,
}

# 默认来源可信度（BTDigg）
DEFAULT_PROVIDER_SCORE = 60


@dataclass
class ScoreBreakdown:
    """分数明细"""

    match: int = 0
    quality: int = 0
    subtitle_audio: int = 0
    health: int = 0
    provider: int = 0


@dataclass
class ScoreReasons:
    """评分理由"""

    match: list[str] = field(default_factory=list)
    quality: list[str] = field(default_factory=list)
    subtitle_audio: list[str] = field(default_factory=list)
    health: list[str] = field(default_factory=list)
    provider: list[str] = field(default_factory=list)


@dataclass
class RankedResource:
    """评分后的资源"""

    resource: NormalizedResource
    score_total: float
    score_breakdown: ScoreBreakdown
    score_reasons: ScoreReasons
    match_group: str  # 'primary' | 'possible' | 'rejected'


def get_match_group(match_score: int) -> str:
    """
    根据匹配度分数确定分组

    Args:
        match_score: 匹配度分数（0-100）

    Returns:
        分组: 'primary' | 'possible' | 'rejected'
    """
    if match_score >= 70:
        return "primary"
    elif match_score >= 40:
        return "possible"
    else:
        return "rejected"


def calculate_total_score(breakdown: ScoreBreakdown) -> float:
    """
    计算综合分

    使用加权平均，保留 1 位小数

    Args:
        breakdown: 分数明细

    Returns:
        综合分（0-100）
    """
    total = (
        breakdown.match * SCORE_WEIGHTS["match"]
        + breakdown.quality * SCORE_WEIGHTS["quality"]
        + breakdown.subtitle_audio * SCORE_WEIGHTS["subtitle_audio"]
        + breakdown.health * SCORE_WEIGHTS["health"]
        + breakdown.provider * SCORE_WEIGHTS["provider"]
    )

    # 保留 1 位小数
    return round(total, 1)


def rank_resource(
    resource: NormalizedResource,
    movie_title: str,
    original_title: str | None = None,
    localized_title: str | None = None,
    year: int | None = None,
    provider_score: int | None = None,
) -> RankedResource:
    """
    对单个资源进行评分

    Args:
        resource: 归一化后的资源
        movie_title: TMDB 标题
        original_title: 原始标题
        localized_title: 本地化标题
        year: 年份
        provider_score: 来源可信度（可选，默认 60）

    Returns:
        评分后的资源
    """
    # 1. 匹配度评分
    match_score_val, match_reasons = calculate_match_score(
        resource_title=resource.title,
        movie_title=movie_title,
        original_title=original_title,
        localized_title=localized_title,
        year=year,
    )

    # 2. 画质评分
    quality_score_val, quality_reasons = calculate_quality_score(resource.tags)

    # 3. 字幕音轨评分
    subtitle_audio_score_val, subtitle_audio_reasons = calculate_subtitle_audio_score(
        resource.tags
    )

    # 4. 健康度评分
    health_score_val, health_reasons = calculate_health_score(resource.seeders)

    # 5. 来源可信度
    provider_score_val = provider_score if provider_score is not None else DEFAULT_PROVIDER_SCORE
    provider_reasons = [f"来源可信度: {provider_score_val}"]

    # 构建分数明细
    breakdown = ScoreBreakdown(
        match=match_score_val,
        quality=quality_score_val,
        subtitle_audio=subtitle_audio_score_val,
        health=health_score_val,
        provider=provider_score_val,
    )

    # 构建评分理由
    reasons = ScoreReasons(
        match=match_reasons,
        quality=quality_reasons,
        subtitle_audio=subtitle_audio_reasons,
        health=health_reasons,
        provider=provider_reasons,
    )

    # 计算综合分
    total_score = calculate_total_score(breakdown)

    # 确定分组（基于匹配度）
    match_group = get_match_group(match_score_val)

    return RankedResource(
        resource=resource,
        score_total=total_score,
        score_breakdown=breakdown,
        score_reasons=reasons,
        match_group=match_group,
    )


def rank_resources(
    resources: list[NormalizedResource],
    movie_title: str,
    original_title: str | None = None,
    localized_title: str | None = None,
    year: int | None = None,
    provider_score: int | None = None,
) -> tuple[list[RankedResource], list[RankedResource], list[RankedResource]]:
    """
    对资源列表进行评分和分组

    Args:
        resources: 归一化后的资源列表
        movie_title: TMDB 标题
        original_title: 原始标题
        localized_title: 本地化标题
        year: 年份
        provider_score: 来源可信度（可选）

    Returns:
        (主列表, 可能相关列表, 拒绝列表)
    """
    primary: list[RankedResource] = []
    possible: list[RankedResource] = []
    rejected: list[RankedResource] = []

    for resource in resources:
        ranked = rank_resource(
            resource=resource,
            movie_title=movie_title,
            original_title=original_title,
            localized_title=localized_title,
            year=year,
            provider_score=provider_score,
        )

        if ranked.match_group == "primary":
            primary.append(ranked)
        elif ranked.match_group == "possible":
            possible.append(ranked)
        else:
            rejected.append(ranked)

    # 按综合分降序排序
    primary.sort(key=lambda x: x.score_total, reverse=True)
    possible.sort(key=lambda x: x.score_total, reverse=True)
    rejected.sort(key=lambda x: x.score_total, reverse=True)

    return primary, possible, rejected


def rank_to_dict(ranked: RankedResource) -> dict:
    """
    将 RankedResource 转换为字典（便于序列化）

    Args:
        ranked: 评分后的资源

    Returns:
        字典
    """
    return {
        "title": ranked.resource.title,
        "magnet_uri": ranked.resource.magnet_uri,
        "info_hash": ranked.resource.info_hash,
        "size_bytes": ranked.resource.size_bytes,
        "seeders": ranked.resource.seeders,
        "files": ranked.resource.files,
        "published_at": ranked.resource.published_at,
        "detail_url": ranked.resource.detail_url,
        "tags": {
            "quality": ranked.resource.tags.quality,
            "source": ranked.resource.tags.source,
            "codec": ranked.resource.tags.codec,
            "hdr": ranked.resource.tags.hdr,
            "subtitle": ranked.resource.tags.subtitle,
            "audio": ranked.resource.tags.audio,
        },
        "score_total": ranked.score_total,
        "score_breakdown": {
            "match": ranked.score_breakdown.match,
            "quality": ranked.score_breakdown.quality,
            "subtitle_audio": ranked.score_breakdown.subtitle_audio,
            "health": ranked.score_breakdown.health,
            "provider": ranked.score_breakdown.provider,
        },
        "score_reasons": {
            "match": ranked.score_reasons.match,
            "quality": ranked.score_reasons.quality,
            "subtitle_audio": ranked.score_reasons.subtitle_audio,
            "health": ranked.score_reasons.health,
            "provider": ranked.score_reasons.provider,
        },
        "match_group": ranked.match_group,
    }


def rank_to_json(ranked: RankedResource) -> str:
    """
    将 RankedResource 转换为 JSON 字符串

    Args:
        ranked: 评分后的资源

    Returns:
        JSON 字符串
    """
    return json.dumps(rank_to_dict(ranked), ensure_ascii=False, indent=2)
