# 健康度评分

from __future__ import annotations

import math


def calculate_health_score(seeders: int | None) -> tuple[int, list[str]]:
    """
    计算健康度分数

    评分规则：
    - 基于做种数标准化
    - 缺失时给 50 分（中性分）
    - 使用对数曲线避免少数做种者得分过低

    Args:
        seeders: 做种数

    Returns:
        (分数, 理由列表)
    """
    reasons: list[str] = []

    if seeders is None:
        reasons.append("做种数未知，给予中性分")
        return 50, reasons

    if seeders < 0:
        reasons.append("做种数异常，给予中性分")
        return 50, reasons

    # 使用饱和曲线计算分数
    # 0 seeders -> 10 分
    # 3 seeders -> ~35 分
    # 10 seeders -> ~59 分
    # 20 seeders -> ~74 分
    # 50 seeders -> ~87 分
    # 100 seeders -> ~93 分
    # 500+ seeders -> ~99 分

    if seeders == 0:
        score = 10
        reasons.append("无做种者，下载可能很慢")
    else:
        # 饱和曲线: 10 + 90 * seeders / (seeders + 8)
        score = 10 + 90 * seeders / (seeders + 8)
        score = int(round(score))

        if seeders >= 100:
            reasons.append(f"做种数充足: {seeders}")
        elif seeders >= 10:
            reasons.append(f"做种数适中: {seeders}")
        elif seeders >= 5:
            reasons.append(f"做种数较少: {seeders}")
        else:
            reasons.append(f"做种数很少: {seeders}")

    # 确保分数在 0-100 范围内
    score = max(0, min(100, score))

    return score, reasons
