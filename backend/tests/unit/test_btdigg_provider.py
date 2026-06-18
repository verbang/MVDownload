# BTDigg Provider 单元测试

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx

from app.providers.btdigg_provider import BTDiggProvider
from app.providers.resource_provider import ResourceProvider


# 测试 fixtures 路径
FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "btdigg"


@pytest.fixture
def sample_response():
    """加载 BTDigg 原始响应 fixture"""
    with open(FIXTURES_DIR / "sample_response.json", "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def sample_results():
    """加载解析后期望结果 fixture"""
    with open(FIXTURES_DIR / "sample_results.json", "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def provider():
    """创建 BTDiggProvider 实例"""
    return BTDiggProvider(base_url="https://test.btdig.com", timeout=5.0)


# ========== 接口实现测试 ==========


def test_provider_implements_interface():
    """测试 BTDiggProvider 实现了 ResourceProvider 接口"""
    assert issubclass(BTDiggProvider, ResourceProvider)


def test_provider_has_name_attribute():
    """测试 provider 有 name 属性"""
    provider = BTDiggProvider()
    assert provider.name == "btdigg"


def test_provider_default_values():
    """测试 provider 默认配置值"""
    provider = BTDiggProvider()
    assert provider.base_url == "https://btdig.com"
    assert provider.timeout == 10


# ========== parse_result 测试 ==========


def test_parse_result_basic(provider, sample_response):
    """测试基本解析功能"""
    raw = sample_response["result"][0]
    result = provider.parse_result(raw)

    assert result["provider"] == "btdigg"
    assert result["title"] == "Inception.2010.1080p.BluRay.x264-GROUP"
    assert result["info_hash"] == "a1b2c3d4e5f6789012345678901234567890abcd"
    assert result["size_bytes"] == 23456789012
    assert result["seeders"] == 125
    assert result["leechers"] == 45
    assert result["published_at"] == "2023-01-15T10:30:00Z"
    assert result["detail_url"] == "https://btdig.com/torrent/inception-2010-1080p-blu-ray"
    assert result["raw"] == raw


def test_parse_result_from_info_hash(provider):
    """测试从 info_hash 构建 magnet 链接"""
    raw = {
        "title": "Test.Torrent.2023",
        "info_hash": "a1b2c3d4e5f6789012345678901234567890abcd",
        "size": "1000000",
    }
    result = provider.parse_result(raw)

    assert "magnet:?xt=urn:btih:" in result["magnet_uri"]
    assert "a1b2c3d4e5f6789012345678901234567890abcd" in result["magnet_uri"]
    assert result["info_hash"] == "a1b2c3d4e5f6789012345678901234567890abcd"


def test_parse_result_with_string_size(provider):
    """测试解析字符串格式的文件大小"""
    raw = {
        "title": "Test.Torrent",
        "magnet": "magnet:?xt=urn:btih:a1b2c3d4e5f6789012345678901234567890abcd",
        "size": "1.5 GB",
    }
    result = provider.parse_result(raw)

    assert result["size_bytes"] == int(1.5 * 1024**3)


def test_parse_result_with_mb_size(provider):
    """测试解析 MB 单位的文件大小"""
    raw = {
        "title": "Test.Torrent",
        "magnet": "magnet:?xt=urn:btih:a1b2c3d4e5f6789012345678901234567890abcd",
        "size": "500 MB",
    }
    result = provider.parse_result(raw)

    assert result["size_bytes"] == int(500 * 1024**2)


def test_parse_result_with_missing_fields(provider):
    """测试缺少可选字段时的处理"""
    raw = {
        "title": "Minimal.Torrent",
        "magnet": "magnet:?xt=urn:btih:a1b2c3d4e5f6789012345678901234567890abcd",
    }
    result = provider.parse_result(raw)

    assert result["provider"] == "btdigg"
    assert result["title"] == "Minimal.Torrent"
    assert result["size_bytes"] is None
    assert result["seeders"] is None
    assert result["leechers"] is None
    assert result["published_at"] is None
    assert result["detail_url"] is None


def test_parse_result_with_invalid_size(provider):
    """测试无效文件大小的处理"""
    raw = {
        "title": "Test.Torrent",
        "magnet": "magnet:?xt=urn:btih:a1b2c3d4e5f6789012345678901234567890abcd",
        "size": "invalid",
    }
    result = provider.parse_result(raw)

    assert result["size_bytes"] is None


def test_parse_result_with_zero_seeders(provider):
    """测试做种数为 0 的情况"""
    raw = {
        "title": "Dead.Torrent",
        "magnet": "magnet:?xt=urn:btih:a1b2c3d4e5f6789012345678901234567890abcd",
        "seeders": 0,
        "leechers": 12,
    }
    result = provider.parse_result(raw)

    assert result["seeders"] == 0
    assert result["leechers"] == 12


# ========== _extract_info_hash 测试 ==========


def test_extract_info_hash_from_magnet(provider):
    """测试从 magnet 链接提取 info_hash"""
    magnet = "magnet:?xt=urn:btih:a1b2c3d4e5f6789012345678901234567890abcd&dn=Test"
    result = provider._extract_info_hash(magnet)

    assert result == "a1b2c3d4e5f6789012345678901234567890abcd"


def test_extract_info_hash_lowercase(provider):
    """测试提取的 info_hash 会转为小写"""
    magnet = "magnet:?xt=urn:btih:ABCDEF1234567890ABCDEF1234567890ABCDEF12"
    result = provider._extract_info_hash(magnet)

    assert result == "abcdef1234567890abcdef1234567890abcdef12"


def test_extract_info_hash_empty(provider):
    """测试空 magnet 链接"""
    result = provider._extract_info_hash("")
    assert result is None


def test_extract_info_hash_none(provider):
    """测试 None magnet 链接"""
    result = provider._extract_info_hash(None)
    assert result is None


# ========== _parse_size 测试 ==========


def test_parse_size_integer(provider):
    """测试解析整数大小"""
    result = provider._parse_size(1234567890)
    assert result == 1234567890


def test_parse_size_float(provider):
    """测试解析浮点数大小"""
    result = provider._parse_size(1234567890.5)
    assert result == 1234567890


def test_parse_size_string_number(provider):
    """测试解析字符串数字"""
    result = provider._parse_size("1234567890")
    assert result == 1234567890


def test_parse_size_string_gb(provider):
    """测试解析 GB 单位"""
    result = provider._parse_size("2.5 GB")
    assert result == int(2.5 * 1024**3)


def test_parse_size_string_kb(provider):
    """测试解析 KB 单位"""
    result = provider._parse_size("100 KB")
    assert result == int(100 * 1024)


def test_parse_size_string_tb(provider):
    """测试解析 TB 单位"""
    result = provider._parse_size("1 TB")
    assert result == 1024**4


def test_parse_size_none(provider):
    """测试 None 值"""
    result = provider._parse_size(None)
    assert result is None


def test_parse_size_invalid(provider):
    """测试无效值"""
    result = provider._parse_size("invalid")
    assert result is None


# ========== _parse_int 测试 ==========


def test_parse_int_valid(provider):
    """测试解析有效整数"""
    result = provider._parse_int(42)
    assert result == 42


def test_parse_int_string(provider):
    """测试解析字符串整数"""
    result = provider._parse_int("42")
    assert result == 42


def test_parse_int_none(provider):
    """测试解析 None"""
    result = provider._parse_int(None)
    assert result is None


def test_parse_int_invalid(provider):
    """测试解析无效值"""
    result = provider._parse_int("not a number")
    assert result is None


def test_parse_int_float(provider):
    """测试解析浮点数"""
    result = provider._parse_int(3.14)
    assert result == 3
