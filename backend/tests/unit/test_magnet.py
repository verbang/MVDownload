# Magnet 解析工具测试

import pytest

from app.utils.magnet import (
    extract_display_name,
    extract_info_hash,
    is_valid_magnet,
    normalize_info_hash,
    parse_magnet,
)


class TestIsValidMagnet:
    """测试 magnet 格式验证"""

    def test_valid_magnet_hex_hash(self):
        """测试有效的 40 位十六进制 hash"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=Test"
        assert is_valid_magnet(magnet) is True

    def test_valid_magnet_base32_hash(self):
        """测试有效的 32 位 Base32 hash"""
        magnet = "magnet:?xt=urn:btih:ABCDEFGHIJKLMNOPQRSTUVWXYZ234567&dn=Test"
        assert is_valid_magnet(magnet) is True

    def test_valid_magnet_lowercase(self):
        """测试小写格式"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd"
        assert is_valid_magnet(magnet) is True

    def test_valid_magnet_uppercase(self):
        """测试大写格式"""
        magnet = "magnet:?xt=urn:btih:ABC123DEF456789012345678901234567890ABCD"
        assert is_valid_magnet(magnet) is True

    def test_invalid_magnet_no_prefix(self):
        """测试无 magnet: 前缀"""
        assert is_valid_magnet("xt=urn:btih:abc123def456789012345678901234567890abcd") is False

    def test_invalid_magnet_no_btih(self):
        """测试无 btih 参数"""
        assert is_valid_magnet("magnet:?xt=urn:other:abc123") is False

    def test_invalid_magnet_short_hash(self):
        """测试过短的 hash"""
        assert is_valid_magnet("magnet:?xt=urn:btih:abc123") is False

    def test_invalid_magnet_long_hash(self):
        """测试过长的 hash"""
        magnet = "magnet:?xt=urn:btih:" + "a" * 41
        assert is_valid_magnet(magnet) is False

    def test_invalid_magnet_non_hex(self):
        """测试非十六进制字符"""
        magnet = "magnet:?xt=urn:btih:" + "g" * 40
        assert is_valid_magnet(magnet) is False

    def test_invalid_magnet_none(self):
        """测试 None 输入"""
        assert is_valid_magnet(None) is False

    def test_invalid_magnet_empty(self):
        """测试空字符串"""
        assert is_valid_magnet("") is False

    def test_invalid_magnet_not_string(self):
        """测试非字符串输入"""
        assert is_valid_magnet(123) is False


class TestExtractInfoHash:
    """测试 info hash 提取"""

    def test_extract_hex_hash(self):
        """提取 40 位十六进制 hash"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=Test"
        result = extract_info_hash(magnet)
        assert result == "abc123def456789012345678901234567890abcd"

    def test_extract_hex_hash_lowercase(self):
        """提取的 hash 转为小写"""
        magnet = "magnet:?xt=urn:btih:ABC123DEF456789012345678901234567890ABCD"
        result = extract_info_hash(magnet)
        assert result == "abc123def456789012345678901234567890abcd"

    def test_extract_base32_hash(self):
        """提取 32 位 Base32 hash 并转换为十六进制"""
        # 使用已知的 Base32 hash (32 字符 = 20 字节 = 160 位)
        # VPASHXXUKZ4JAERUKZ4JAERUKZ4JBK6N 是 abc123def456789012345678901234567890abcd 的 Base32 编码
        magnet = "magnet:?xt=urn:btih:VPASHXXUKZ4JAERUKZ4JAERUKZ4JBK6N"
        result = extract_info_hash(magnet)
        # 验证转换后的长度为 40
        assert len(result) == 40
        assert result == "abc123def456789012345678901234567890abcd"

    def test_extract_hash_with_extra_params(self):
        """提取带额外参数的 hash"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&tr=tracker1&dn=Movie"
        result = extract_info_hash(magnet)
        assert result == "abc123def456789012345678901234567890abcd"

    def test_extract_hash_case_insensitive(self):
        """btih 标签大小写不敏感"""
        magnet = "magnet:?xt=urn:BTIH:abc123def456789012345678901234567890abcd"
        result = extract_info_hash(magnet)
        assert result == "abc123def456789012345678901234567890abcd"

    def test_extract_hash_empty(self):
        """无 hash 返回空字符串"""
        magnet = "magnet:?xt=urn:other:value"
        result = extract_info_hash(magnet)
        assert result == ""

    def test_extract_hash_none(self):
        """None 输入返回空字符串"""
        result = extract_info_hash(None)
        assert result == ""


class TestExtractDisplayName:
    """测试显示名称提取"""

    def test_extract_dn(self):
        """提取 dn 参数"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=Movie.Name.2020"
        result = extract_display_name(magnet)
        assert result == "Movie.Name.2020"

    def test_extract_dn_encoded(self):
        """提取 URL 编码的 dn 参数"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=Movie%20Name"
        result = extract_display_name(magnet)
        assert result == "Movie Name"

    def test_extract_dn_chinese(self):
        """提取中文 dn 参数"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=%E7%9B%97%E6%A2%A6%E7%A9%BA%E9%97%B4"
        result = extract_display_name(magnet)
        assert "盗梦空间" in result

    def test_extract_dn_empty(self):
        """无 dn 参数返回空字符串"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd"
        result = extract_display_name(magnet)
        assert result == ""

    def test_extract_dn_none(self):
        """None 输入返回空字符串"""
        result = extract_display_name(None)
        assert result == ""


class TestParseMagnet:
    """测试完整 magnet 解析"""

    def test_parse_valid_magnet(self):
        """解析有效的 magnet"""
        magnet = "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=Movie.Name.2020"
        result = parse_magnet(magnet)
        assert result is not None
        assert result.info_hash == "abc123def456789012345678901234567890abcd"
        assert result.display_name == "Movie.Name.2020"
        assert result.raw_uri == magnet

    def test_parse_invalid_magnet(self):
        """解析无效的 magnet 返回 None"""
        result = parse_magnet("invalid:magnet")
        assert result is None

    def test_parse_magnet_none(self):
        """解析 None 返回 None"""
        result = parse_magnet(None)
        assert result is None


class TestNormalizeInfoHash:
    """测试 info hash 标准化"""

    def test_normalize_lowercase(self):
        """小写 hash 保持不变"""
        hash_val = "abc123def456789012345678901234567890abcd"
        result = normalize_info_hash(hash_val)
        assert result == hash_val

    def test_normalize_uppercase(self):
        """大写 hash 转为小写"""
        hash_val = "ABC123DEF456789012345678901234567890ABCD"
        result = normalize_info_hash(hash_val)
        assert result == hash_val.lower()

    def test_normalize_base32(self):
        """Base32 hash 转换为十六进制"""
        # VPASHXXUKZ4JAERUKZ4JAERUKZ4JBK6N 是 abc123def456789012345678901234567890abcd 的 Base32 编码
        hash_val = "VPASHXXUKZ4JAERUKZ4JAERUKZ4JBK6N"
        result = normalize_info_hash(hash_val)
        assert len(result) == 40
        assert result == "abc123def456789012345678901234567890abcd"

    def test_normalize_empty(self):
        """空字符串返回空字符串"""
        result = normalize_info_hash("")
        assert result == ""

    def test_normalize_none(self):
        """None 返回空字符串"""
        result = normalize_info_hash(None)
        assert result == ""
