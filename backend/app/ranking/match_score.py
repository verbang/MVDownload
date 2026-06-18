# 匹配度评分

from __future__ import annotations

import re


def calculate_match_score(
    resource_title: str,
    movie_title: str,
    original_title: str | None = None,
    localized_title: str | None = None,
    year: int | None = None,
) -> tuple[int, list[str]]:
    """
    计算资源与影片的匹配度

    评分维度：
    1. 标题匹配（60分）
    2. 年份匹配（30分）
    3. 完整度加分（10分）

    Args:
        resource_title: 资源标题
        movie_title: TMDB 标题
        original_title: 原始标题
        localized_title: 本地化标题
        year: 年份

    Returns:
        (分数, 理由列表)
    """
    score = 0
    reasons: list[str] = []

    # 标准化标题用于比较
    resource_lower = resource_title.lower()
    titles_to_check = [movie_title]
    if original_title:
        titles_to_check.append(original_title)
    if localized_title:
        titles_to_check.append(localized_title)

    # 1. 标题匹配（60分）
    title_score, title_reasons = _calculate_title_score(
        resource_lower, titles_to_check
    )
    score += title_score
    reasons.extend(title_reasons)

    # 2. 年份匹配（30分）
    if year:
        year_score, year_reasons = _calculate_year_score(resource_lower, year)
        score += year_score
        reasons.extend(year_reasons)
    else:
        # 无年份信息，给中性分
        score += 15
        reasons.append("无年份信息")

    # 3. 完整度加分（10分）
    completeness_score, completeness_reasons = _calculate_completeness_score(
        resource_title
    )
    score += completeness_score
    reasons.extend(completeness_reasons)

    # 确保分数在 0-100 范围内
    score = max(0, min(100, score))

    return score, reasons


def _calculate_title_score(
    resource_lower: str, titles: list[str]
) -> tuple[int, list[str]]:
    """
    计算标题匹配分数

    返回 (分数, 理由)
    """
    score = 0
    reasons: list[str] = []

    best_match = False
    partial_match = False

    for title in titles:
        if not title:
            continue

        title_lower = title.lower().strip()

        # 完全匹配（去除空格和标点后）
        normalized_resource = re.sub(r"[\s.\-_]", "", resource_lower)
        normalized_title = re.sub(r"[\s.\-_]", "", title_lower)

        if normalized_title in normalized_resource:
            best_match = True
            score = 60
            reasons.append(f"标题完全匹配: {title}")
            break

        # 部分匹配（标题中的关键词在资源中出现）
        title_words = set(re.findall(r"\w+", title_lower))
        resource_words = set(re.findall(r"\w+", resource_lower))

        if title_words:
            match_ratio = len(title_words & resource_words) / len(title_words)
            if match_ratio >= 0.6:
                partial_match = True
                partial_score = int(40 * match_ratio)
                if partial_score > score - 10:  # 不超过完全匹配
                    score = partial_score
                    reasons.append(f"标题部分匹配: {title} (覆盖率 {match_ratio:.0%})")

    if not best_match and not partial_match:
        score = 10
        reasons.append("标题匹配度低")

    return score, reasons


def _calculate_year_score(resource_lower: str, year: int) -> tuple[int, list[str]]:
    """
    计算年份匹配分数

    返回 (分数, 理由)
    """
    score = 0
    reasons: list[str] = []

    # 在资源标题中查找年份
    year_matches = re.findall(r"\b(?:19|20)\d{2}\b", resource_lower)

    if not year_matches:
        # 无年份信息，给中性分
        score = 15
        reasons.append("资源中无年份信息")
        return score, reasons

    year_str = str(year)

    if year_str in year_matches:
        # 年份完全匹配
        score = 30
        reasons.append(f"年份匹配: {year}")
    else:
        # 年份不匹配（可能是其他年份）
        found_years = [int(y) for y in year_matches]
        min_diff = min(abs(y - year) for y in found_years)

        if min_diff <= 1:
            # 相近年份（±1年）
            score = 20
            reasons.append(f"年份相近: {found_years[0]} (差异 {min_diff} 年)")
        elif min_diff <= 3:
            # 可能是同一系列或续集
            score = 10
            reasons.append(f"年份差异较大: {found_years[0]} (差异 {min_diff} 年)")
        else:
            # 明显不同年份（惩罚）
            score = -5
            reasons.append(f"年份不匹配: 资源 {found_years[0]}, 期望 {year}")

    return score, reasons


def _calculate_completeness_score(resource_title: str) -> tuple[int, list[str]]:
    """
    计算完整度加分

    返回 (分数, 理由)
    """
    score = 0
    reasons: list[str] = []

    # 检查是否包含常见资源标识
    indicators = [
        r"bluray|blu-ray",
        r"web-dl|webrip",
        r"1080[pP]|720[pP]|2160[pP]|4[kK]",
        r"x264|x265|hevc|avc",
    ]

    found_count = sum(
        1 for pattern in indicators if re.search(pattern, resource_title.lower())
    )

    if found_count >= 3:
        score = 10
        reasons.append("资源信息完整")
    elif found_count >= 2:
        score = 5
        reasons.append("资源信息较完整")

    return score, reasons
