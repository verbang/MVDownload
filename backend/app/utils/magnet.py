# Magnet URI 解析工具

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass
class MagnetInfo:
    """Magnet URI 解析结果"""

    info_hash: str
    display_name: str
    raw_uri: str


def is_valid_magnet(magnet_uri: str | None) -> bool:
    """
    验证 magnet URI 格式有效性

    Args:
        magnet_uri: magnet 链接

    Returns:
        是否有效
    """
    if not magnet_uri or not isinstance(magnet_uri, str):
        return False

    # 必须以 magnet:? 开头
    if not magnet_uri.lower().startswith("magnet:?"):
        return False

    # 必须包含 btih
    if "btih:" not in magnet_uri.lower():
        return False

    # 提取 info hash 并验证格式
    info_hash = extract_info_hash(magnet_uri)
    if not info_hash:
        return False

    # info hash 应该是 40 位十六进制（SHA-1）或 32 位（Base32）
    if len(info_hash) == 40:
        return bool(re.fullmatch(r"[0-9a-fA-F]{40}", info_hash))
    elif len(info_hash) == 32:
        # Base32 编码的 info hash
        return bool(re.fullmatch(r"[A-Za-z2-7]{32}", info_hash))

    return False


def extract_info_hash(magnet_uri: str) -> str:
    """
    从 magnet URI 提取 info hash

    Args:
        magnet_uri: magnet 链接

    Returns:
        info hash（小写十六进制），提取失败返回空字符串
    """
    if not magnet_uri:
        return ""

    # 匹配 btih: 后面的 hash 值（确保后面不是字母数字字符，拒绝过长 hash）
    match = re.search(r"btih:([A-Za-z0-9]{32,40})(?=[^A-Za-z0-9]|$)", magnet_uri, re.IGNORECASE)
    if not match:
        return ""

    info_hash = match.group(1)

    # 如果是 32 位 Base32，转换为 40 位十六进制
    if len(info_hash) == 32:
        try:
            import base64

            # Base32 解码
            decoded = base64.b32decode(info_hash.upper())
            info_hash = decoded.hex()
        except Exception:
            # 解码失败，返回原始值（小写）
            return info_hash.lower()

    return info_hash.lower()


def extract_display_name(magnet_uri: str) -> str:
    """
    从 magnet URI 提取显示名称（dn 参数）

    Args:
        magnet_uri: magnet 链接

    Returns:
        显示名称，提取失败返回空字符串
    """
    if not magnet_uri:
        return ""

    try:
        parsed = urlparse(magnet_uri)
        params = parse_qs(parsed.query)

        # dn 参数
        dn_values = params.get("dn", [])
        if dn_values:
            return dn_values[0]

    except Exception:
        pass

    return ""


def parse_magnet(magnet_uri: str) -> MagnetInfo | None:
    """
    解析 magnet URI

    Args:
        magnet_uri: magnet 链接

    Returns:
        MagnetInfo 对象，解析失败返回 None
    """
    if not is_valid_magnet(magnet_uri):
        return None

    info_hash = extract_info_hash(magnet_uri)
    display_name = extract_display_name(magnet_uri)

    return MagnetInfo(
        info_hash=info_hash,
        display_name=display_name,
        raw_uri=magnet_uri,
    )


def normalize_info_hash(info_hash: str) -> str:
    """
    标准化 info hash 为小写十六进制

    Args:
        info_hash: 原始 info hash

    Returns:
        标准化后的 info hash
    """
    if not info_hash:
        return ""

    info_hash = info_hash.strip().lower()

    # 如果是 32 位 Base32，转换为 40 位十六进制
    if len(info_hash) == 32 and re.fullmatch(r"[a-z2-7]{32}", info_hash):
        try:
            import base64

            decoded = base64.b32decode(info_hash.upper())
            return decoded.hex()
        except Exception:
            pass

    return info_hash
