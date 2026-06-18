# 搜索关键词生成服务

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class MovieCandidate:
    """影片候选信息（来自 TMDB 识别）"""

    tmdb_id: int
    title: str
    original_title: str | None = None
    localized_title: str | None = None
    year: int | None = None
    alternative_titles: list[str] = field(default_factory=list)


def generate_keywords(candidate: MovieCandidate, max_keywords: int = 6) -> list[str]:
    """
    从影片候选生成搜索关键词

    规则：
    1. 使用 original_title 作为主关键词
    2. 提取中文/英文别名作为备选
    3. 添加年份作为可选关键词
    4. 去重、排序

    Args:
        candidate: 影片候选信息
        max_keywords: 最大关键词数量

    Returns:
        关键词列表（按优先级排序）
    """
    keywords: list[str] = []

    # 1. 主关键词：original_title + 年份
    primary_title = _get_primary_title(candidate)
    if primary_title:
        if candidate.year:
            keywords.append(f"{primary_title} {candidate.year}")
        keywords.append(primary_title)

    # 2. 备选标题 + 年份
    secondary_title = _get_secondary_title(candidate)
    if secondary_title and secondary_title != primary_title:
        if candidate.year:
            keywords.append(f"{secondary_title} {candidate.year}")
        keywords.append(secondary_title)

    # 2.5 标题（当与主标题和备选标题都不同时）
    title_normalized = _normalize_title(candidate.title) if candidate.title else None
    if title_normalized and title_normalized != primary_title and title_normalized != secondary_title:
        if candidate.year:
            keywords.append(f"{title_normalized} {candidate.year}")
        keywords.append(title_normalized)

    # 3. 别名
    for alias in candidate.alternative_titles:
        normalized = _normalize_title(alias)
        if normalized and normalized not in [_normalize_title(k) for k in keywords]:
            if candidate.year:
                keywords.append(f"{normalized} {candidate.year}")
            keywords.append(normalized)

    # 4. 去重（基于标准化后的标题）
    keywords = _deduplicate_keywords(keywords)

    # 5. 限制数量
    return keywords[:max_keywords]


def _get_primary_title(candidate: MovieCandidate) -> str:
    """获取主标题（优先 original_title）"""
    title = candidate.original_title or candidate.title
    return _normalize_title(title)


def _get_secondary_title(candidate: MovieCandidate) -> str | None:
    """获取备选标题"""
    # 如果有 localized_title 且与 original_title 不同
    if candidate.localized_title and candidate.localized_title != candidate.original_title:
        return _normalize_title(candidate.localized_title)

    # 如果 title 与 original_title 不同
    if candidate.title and candidate.title != candidate.original_title:
        return _normalize_title(candidate.title)

    return None


def _normalize_title(title: str) -> str:
    """
    标准化标题
    - 去除首尾空格
    - 移除多余空格
    - 保留中文、英文、数字和常见标点
    """
    if not title:
        return ""

    # 去除首尾空格
    title = title.strip()

    # 移除多余空格
    title = re.sub(r"\s+", " ", title)

    # 移除特殊字符（保留中文、英文、数字、空格、点、冒号、连字符）
    title = re.sub(r"[^\w\s一-鿿.:：\-]", "", title)

    return title.strip()


def _deduplicate_keywords(keywords: list[str]) -> list[str]:
    """去重关键词（基于标准化后的标题）"""
    seen: set[str] = set()
    result: list[str] = []

    for keyword in keywords:
        normalized = _normalize_keyword(keyword)
        if normalized not in seen:
            seen.add(normalized)
            result.append(keyword)

    return result


def _normalize_keyword(keyword: str) -> str:
    """标准化关键词用于去重比较"""
    # 转小写并去除首尾空格进行比较
    return keyword.lower().strip()
