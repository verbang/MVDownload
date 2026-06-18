# 画质质量评分

from __future__ import annotations

from app.services.resource_normalizer import ResourceTags


def calculate_quality_score(tags: ResourceTags) -> tuple[int, list[str]]:
    """
    计算画质质量分数

    评分维度：
    1. 分辨率（40分）
    2. 片源（30分）
    3. 编码（20分）
    4. HDR（10分）

    Args:
        tags: 资源标签

    Returns:
        (分数, 理由列表)
    """
    score = 0
    reasons: list[str] = []

    # 1. 分辨率评分（40分）
    resolution_score, resolution_reasons = _calculate_resolution_score(tags.quality)
    score += resolution_score
    reasons.extend(resolution_reasons)

    # 2. 片源评分（30分）
    source_score, source_reasons = _calculate_source_score(tags.source)
    score += source_score
    reasons.extend(source_reasons)

    # 3. 编码评分（20分）
    codec_score, codec_reasons = _calculate_codec_score(tags.codec)
    score += codec_score
    reasons.extend(codec_reasons)

    # 4. HDR 评分（10分）
    hdr_score, hdr_reasons = _calculate_hdr_score(tags.hdr)
    score += hdr_score
    reasons.extend(hdr_reasons)

    # 确保分数在 0-100 范围内
    score = max(0, min(100, score))

    return score, reasons


def _calculate_resolution_score(quality: str | None) -> tuple[int, list[str]]:
    """
    计算分辨率分数

    返回 (分数, 理由)
    """
    score_map = {
        "4k": 40,
        "1080p": 30,
        "720p": 20,
        "480p": 10,
        "unknown": 15,  # 未知给中性分
    }

    score = score_map.get(quality, 15)
    reasons: list[str] = []

    if quality and quality != "unknown":
        reasons.append(f"分辨率: {quality}")
    else:
        reasons.append("分辨率未知")

    return score, reasons


def _calculate_source_score(source: str | None) -> tuple[int, list[str]]:
    """
    计算片源分数

    返回 (分数, 理由)
    """
    score_map = {
        "Remux": 30,
        "BluRay": 28,
        "WEB-DL": 25,
        "WEBRip": 20,
        "BDRip": 22,
        "CAM": 0,
        "unknown": 15,  # 未知给中性分
    }

    score = score_map.get(source, 15)
    reasons: list[str] = []

    if source and source != "unknown":
        reasons.append(f"片源: {source}")
    else:
        reasons.append("片源未知")

    return score, reasons


def _calculate_codec_score(codec: str | None) -> tuple[int, list[str]]:
    """
    计算编码分数

    返回 (分数, 理由)
    """
    score_map = {
        "H.265": 20,
        "HEVC": 20,
        "AV1": 18,
        "H.264": 15,
        "unknown": 10,  # 未知给中性分
    }

    score = score_map.get(codec, 10)
    reasons: list[str] = []

    if codec and codec != "unknown":
        reasons.append(f"编码: {codec}")
    else:
        reasons.append("编码未知")

    return score, reasons


def _calculate_hdr_score(hdr: str | None) -> tuple[int, list[str]]:
    """
    计算 HDR 分数

    返回 (分数, 理由)
    """
    if not hdr:
        return 5, ["无 HDR 信息"]

    score_map = {
        "Dolby Vision": 10,
        "HDR10": 8,
        "HDR": 7,
    }

    score = score_map.get(hdr, 5)
    reasons: list[str] = [f"HDR: {hdr}"]

    return score, reasons
