# 字幕音轨评分

from __future__ import annotations

from app.services.resource_normalizer import ResourceTags


def calculate_subtitle_audio_score(tags: ResourceTags) -> tuple[int, list[str]]:
    """
    计算字幕音轨分数

    评分维度：
    1. 字幕（60分）
    2. 音轨（40分）

    Args:
        tags: 资源标签

    Returns:
        (分数, 理由列表)
    """
    score = 0
    reasons: list[str] = []

    # 1. 字幕评分（60分）
    subtitle_score, subtitle_reasons = _calculate_subtitle_score(tags.subtitle)
    score += subtitle_score
    reasons.extend(subtitle_reasons)

    # 2. 音轨评分（40分）
    audio_score, audio_reasons = _calculate_audio_score(tags.audio)
    score += audio_score
    reasons.extend(audio_reasons)

    # 确保分数在 0-100 范围内
    score = max(0, min(100, score))

    return score, reasons


def _calculate_subtitle_score(subtitle: str | None) -> tuple[int, list[str]]:
    """
    计算字幕分数

    返回 (分数, 理由)
    """
    score_map = {
        "chinese_dual": 60,  # 中英双语字幕
        "chinese_simplified": 50,  # 简体中文字幕
        "chinese_traditional": 45,  # 繁体中文字幕
        "none": 10,  # 无字幕
        "unknown": 25,  # 未知给中性分
    }

    score = score_map.get(subtitle, 25)
    reasons: list[str] = []

    if subtitle and subtitle != "unknown":
        subtitle_names = {
            "chinese_dual": "中英双语字幕",
            "chinese_simplified": "简体中文字幕",
            "chinese_traditional": "繁体中文字幕",
            "none": "无字幕",
        }
        reasons.append(f"字幕: {subtitle_names.get(subtitle, subtitle)}")
    else:
        reasons.append("字幕信息未知")

    return score, reasons


def _calculate_audio_score(audio: str | None) -> tuple[int, list[str]]:
    """
    计算音轨分数

    返回 (分数, 理由)
    """
    score_map = {
        "dual_audio": 40,  # 双音轨
        "mandarin": 35,  # 国语
        "cantonese": 30,  # 粤语
        "unknown": 20,  # 未知给中性分
    }

    score = score_map.get(audio, 20)
    reasons: list[str] = []

    if audio and audio != "unknown":
        audio_names = {
            "dual_audio": "双音轨",
            "mandarin": "国语音轨",
            "cantonese": "粤语音轨",
        }
        reasons.append(f"音轨: {audio_names.get(audio, audio)}")
    else:
        reasons.append("音轨信息未知")

    return score, reasons
