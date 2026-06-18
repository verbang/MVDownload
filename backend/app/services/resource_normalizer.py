# 资源归一化服务

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ResourceTags:
    """资源标签"""

    quality: str | None = None  # '4k' | '1080p' | '720p' | '480p' | 'unknown'
    source: str | None = None  # 'BluRay' | 'WEB-DL' | 'WEBRip' | 'BDRip' | 'Remux' | 'CAM' | 'unknown'
    codec: str | None = None  # 'H.264' | 'H.265' | 'HEVC' | 'AV1' | 'unknown'
    hdr: str | None = None  # 'HDR10' | 'Dolby Vision' | 'HDR' | None
    subtitle: str | None = None  # 'chinese_simplified' | 'chinese_traditional' | 'chinese_dual' | 'none' | 'unknown'
    audio: str | None = None  # 'mandarin' | 'cantonese' | 'dual_audio' | 'unknown'


@dataclass
class NormalizedResource:
    """归一化后的资源"""

    title: str
    magnet_uri: str
    info_hash: str
    size_bytes: int | None = None
    seeders: int | None = None
    files: list[str] | None = None
    published_at: str | None = None
    detail_url: str | None = None
    tags: ResourceTags = field(default_factory=ResourceTags)
    raw: dict | None = None


def parse_size(size_str: str | None) -> int | None:
    """
    解析文件大小字符串为字节数

    支持格式：
    - "1.5 GB" / "1.5GB"
    - "500 MB" / "500MB"
    - "1234567890"（纯数字）
    - "1.5G" / "500M"

    Args:
        size_str: 大小字符串

    Returns:
        字节数，解析失败返回 None
    """
    if not size_str:
        return None

    size_str = size_str.strip()

    # 纯数字
    if size_str.isdigit():
        return int(size_str)

    # 匹配数字 + 单位
    match = re.match(r"([\d.]+)\s*(B|KB|MB|GB|TB|PB)", size_str, re.IGNORECASE)
    if not match:
        return None

    value = float(match.group(1))
    unit = match.group(2).upper()

    multipliers = {
        "B": 1,
        "KB": 1024,
        "MB": 1024**2,
        "GB": 1024**3,
        "TB": 1024**4,
        "PB": 1024**5,
    }

    return int(value * multipliers.get(unit, 1))


def parse_seeders(seeders_str: str | None) -> int | None:
    """
    解析做种数

    Args:
        seeders_str: 做种数字符串

    Returns:
        做种数，解析失败返回 None
    """
    if not seeders_str:
        return None

    # 移除逗号
    seeders_str = seeders_str.replace(",", "").strip()

    # 提取数字
    match = re.search(r"(\d+)", seeders_str)
    if match:
        return int(match.group(1))

    return None


def extract_tags(title: str) -> ResourceTags:
    """
    从资源标题提取标签

    Args:
        title: 资源标题

    Returns:
        解析出的标签
    """
    title_lower = title.lower()
    title_upper = title.upper()

    tags = ResourceTags()

    # 1. 分辨率/画质
    if re.search(r"2160[pP]|4[kK]", title):
        tags.quality = "4k"
    elif re.search(r"1080[pP]", title):
        tags.quality = "1080p"
    elif re.search(r"720[pP]", title):
        tags.quality = "720p"
    elif re.search(r"480[pP]", title):
        tags.quality = "480p"
    else:
        tags.quality = "unknown"

    # 2. 片源
    if "remux" in title_lower:
        tags.source = "Remux"
    elif "blu-ray" in title_lower or "bluray" in title_lower or "bdrip" in title_lower:
        tags.source = "BluRay"
    elif "web-dl" in title_lower:
        tags.source = "WEB-DL"
    elif "webrip" in title_lower or "web-rip" in title_lower:
        tags.source = "WEBRip"
    elif "cam" in title_lower and "camrip" not in title_lower:
        # 避免误匹配 camera 等词
        if re.search(r"\bcam\b", title_lower):
            tags.source = "CAM"
        else:
            tags.source = "unknown"
    else:
        tags.source = "unknown"

    # 3. 编码
    if "x264" in title_lower or "h.264" in title_lower or "h264" in title_lower or "avc" in title_lower:
        tags.codec = "H.264"
    elif "x265" in title_lower or "h.265" in title_lower or "h265" in title_lower or "hevc" in title_lower:
        tags.codec = "H.265"
    elif "av1" in title_lower:
        tags.codec = "AV1"
    else:
        tags.codec = "unknown"

    # 4. HDR
    if "dolby vision" in title_lower or "dv" in title_lower:
        tags.hdr = "Dolby Vision"
    elif "hdr10" in title_lower:
        tags.hdr = "HDR10"
    elif "hdr" in title_lower:
        tags.hdr = "HDR"
    else:
        tags.hdr = None

    # 5. 字幕
    tags.subtitle = _extract_subtitle(title_lower, title_upper)

    # 6. 音轨
    tags.audio = _extract_audio(title_lower, title_upper)

    return tags


def _extract_subtitle(title_lower: str, title_upper: str) -> str | None:
    """
    提取字幕标签

    支持关键词：
    - 中字、中文字幕、中文、CHS、CHT、Chinese
    - 双语、中英、中英字幕
    - 简体、繁体
    """
    # 双语字幕
    if re.search(r"中英|双语|dual.*sub|bilingual", title_lower):
        return "chinese_dual"

    # 简体中文字幕
    if re.search(r"中[文字]|简体|chs|chinese.*simpl|sc", title_lower):
        return "chinese_simplified"

    # 繁体中文字幕
    if re.search(r"繁体|cht|chinese.*trad|tc", title_lower):
        return "chinese_traditional"

    # 通用中文字幕
    if re.search(r"中文|chinese|sub|字幕", title_lower):
        return "chinese_simplified"  # 默认简体

    # 无字幕
    if re.search(r"no.*sub|无字幕|nosub", title_lower):
        return "none"

    return "unknown"


def _extract_audio(title_lower: str, title_upper: str) -> str | None:
    """
    提取音轨标签

    支持关键词：
    - 国语、普通话、Mandarin、国
    - 粤语、Cantonese、粤
    - 双音轨、Dual Audio
    - RAW、日语
    """
    # 双音轨
    if re.search(r"双音轨|dual.*audio|dual.*aud", title_lower):
        return "dual_audio"

    # 国语/普通话
    if re.search(r"国[语音]|mandarin|普通话|国", title_lower):
        return "mandarin"

    # 粤语
    if re.search(r"粤[语音]|cantonese|粤", title_lower):
        return "cantonese"

    # 日语/RAW
    if re.search(r"raw|日[语音]|japanese|jp", title_lower):
        return "unknown"  # 日语不在 MVP 范围

    return "unknown"


def normalize_resource(raw_data: dict) -> NormalizedResource | None:
    """
    将 BTDigg 原始结果归一化为 Resource 对象

    Args:
        raw_data: 原始数据字典，应包含 title, magnet_uri 等字段

    Returns:
        归一化后的资源，解析失败返回 None
    """
    from app.utils.magnet import extract_info_hash, is_valid_magnet

    # 验证必要字段
    title = raw_data.get("title", "")
    magnet_uri = raw_data.get("magnet_uri", "")

    if not title or not magnet_uri:
        return None

    # 验证 magnet 有效性
    if not is_valid_magnet(magnet_uri):
        return None

    # 提取 info hash
    info_hash = extract_info_hash(magnet_uri)
    if not info_hash:
        return None

    # 解析大小
    size_bytes = None
    if "size_bytes" in raw_data and raw_data["size_bytes"] is not None:
        size_bytes = raw_data["size_bytes"]
    elif "size" in raw_data:
        size_bytes = parse_size(raw_data["size"])

    # 解析做种数
    seeders = None
    if "seeders" in raw_data and raw_data["seeders"] is not None:
        seeders = raw_data["seeders"]
    elif "seeders_str" in raw_data:
        seeders = parse_seeders(raw_data["seeders_str"])

    # 提取标签
    tags = extract_tags(title)

    # 解析文件列表
    files = raw_data.get("files")
    if isinstance(files, str):
        files = [f.strip() for f in files.split(",") if f.strip()]

    return NormalizedResource(
        title=title,
        magnet_uri=magnet_uri,
        info_hash=info_hash,
        size_bytes=size_bytes,
        seeders=seeders,
        files=files,
        published_at=raw_data.get("published_at"),
        detail_url=raw_data.get("detail_url"),
        tags=tags,
        raw=raw_data,
    )
