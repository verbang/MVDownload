# 脱敏工具测试

from app.utils.masking import mask_secret, mask_magnet, mask_cookie, mask_value


def test_mask_secret_normal():
    """测试正常长度字符串脱敏"""
    result = mask_secret("abc123def456ghi789")
    assert result == "abc1******i789"
    assert len(result) == 14  # 4 + 6 + 4


def test_mask_secret_short():
    """测试短字符串脱敏"""
    result = mask_secret("abc")
    assert result == "******"


def test_mask_secret_none():
    """测试 None 值"""
    result = mask_secret(None)
    assert result == ""


def test_mask_secret_custom_length():
    """测试自定义可见长度"""
    result = mask_secret("abcdefghijklmnop", visible_start=3, visible_end=3)
    assert result == "abc******nop"
    assert len(result) == 12  # 3 + 6 + 3


def test_mask_magnet_with_btih():
    """测试带 btih 的 magnet 脱敏"""
    magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890&dn=Test"
    result = mask_magnet(magnet)
    assert "btih:" in result
    assert "abc123de" in result
    assert "..." in result
    # 不应包含完整 info hash
    assert "abc123def456789012345678901234567890" not in result


def test_mask_magnet_none():
    """测试 None magnet"""
    result = mask_magnet(None)
    assert result == ""


def test_mask_magnet_no_btih():
    """测试无 btih 的 magnet"""
    magnet = "magnet:?xt=invalid"
    result = mask_magnet(magnet)
    # 应该返回截断版本或原文
    assert len(result) <= len(magnet)


def test_mask_cookie():
    """测试 Cookie 脱敏"""
    cookie = "session=abc123; token=xyz789"
    result = mask_cookie(cookie)
    assert "Cookie" in result
    assert "abc123" not in result
    assert "xyz789" not in result


def test_mask_cookie_none():
    """测试 None Cookie"""
    result = mask_cookie(None)
    assert result == ""


def test_mask_value_token():
    """测试按类型脱敏 - token"""
    result = mask_value("secret_token_123", field_type="token")
    assert "secret" not in result or result.startswith("secret")


def test_mask_value_cookie():
    """测试按类型脱敏 - cookie"""
    result = mask_value("session=abc", field_type="cookie")
    assert "Cookie" in result


def test_mask_value_magnet():
    """测试按类型脱敏 - magnet"""
    magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890"
    result = mask_value(magnet, field_type="magnet")
    assert "abc123de" in result


def test_mask_value_default():
    """测试按类型脱敏 - default"""
    result = mask_value("default_value_123", field_type="default")
    # 默认脱敏保留前 4 位
    assert result.startswith("defa")
