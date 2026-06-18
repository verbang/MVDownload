# 敏感字段脱敏工具


def mask_secret(value: str | None, visible_start: int = 4, visible_end: int = 4) -> str:
    """
    脱敏敏感字符串

    Args:
        value: 原始值
        visible_start: 开头可见字符数
        visible_end: 结尾可见字符数

    Returns:
        脱敏后的字符串，中间固定6个*号
    """
    if value is None:
        return ""

    if len(value) <= visible_start + visible_end:
        # 太短，全部隐藏
        return "******"

    return value[:visible_start] + "******" + value[-visible_end:]


def mask_magnet(magnet_uri: str | None) -> str:
    """
    脱敏 magnet 链接，只显示 info hash 短码

    Args:
        magnet_uri: 完整 magnet 链接

    Returns:
        脱敏后的字符串
    """
    if magnet_uri is None:
        return ""

    # 提取 info hash
    if "btih:" in magnet_uri.lower():
        start = magnet_uri.lower().find("btih:") + 5
        end = start + 40  # info hash 通常是 40 位十六进制
        info_hash = magnet_uri[start:end]
        return f"magnet:?xt=urn:btih:{info_hash[:8]}..."

    # 无法解析，只显示前 20 个字符
    if len(magnet_uri) > 20:
        return magnet_uri[:20] + "..."

    return magnet_uri


def mask_cookie(cookie: str | None) -> str:
    """
    脱敏 Cookie

    Args:
        cookie: 完整 Cookie

    Returns:
        脱敏后的字符串
    """
    if cookie is None:
        return ""

    # Cookie 完全隐藏，只显示长度
    return f"[Cookie 长度: {len(cookie)}]"


def mask_value(value: str | None, field_type: str = "default") -> str:
    """
    根据字段类型脱敏

    Args:
        value: 原始值
        field_type: 字段类型 (token, cookie, magnet, default)

    Returns:
        脱敏后的字符串
    """
    if value is None:
        return ""

    if field_type == "token":
        return mask_secret(value)
    elif field_type == "cookie":
        return mask_cookie(value)
    elif field_type == "magnet":
        return mask_magnet(value)
    else:
        return mask_secret(value)
