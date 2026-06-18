# BTDigg Provider 集成测试

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx

from app.providers.btdigg_provider import BTDiggProvider


# 测试 fixtures 路径
FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "btdigg"


@pytest.fixture
def sample_response():
    """加载 BTDigg 原始响应 fixture"""
    with open(FIXTURES_DIR / "sample_response.json", "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def provider():
    """创建 BTDiggProvider 实例"""
    return BTDiggProvider(base_url="https://test.btdig.com", timeout=5.0)


# ========== search 方法测试 ==========


@pytest.mark.asyncio
async def test_search_returns_list(provider, sample_response):
    """测试 search 方法返回列表"""
    mock_response = MagicMock()
    mock_response.json.return_value = sample_response
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        results = await provider.search("inception")

        assert isinstance(results, list)
        assert len(results) == 5


@pytest.mark.asyncio
async def test_search_sends_correct_params(provider):
    """测试 search 方法发送正确的参数"""
    mock_response = MagicMock()
    mock_response.json.return_value = {"result": []}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        await provider.search("inception 2010")

        mock_client.get.assert_called_once()
        call_args = mock_client.get.call_args
        assert "q" in call_args.kwargs.get("params", call_args[1].get("params", {}))


@pytest.mark.asyncio
async def test_search_handles_timeout(provider):
    """测试 search 方法处理超时"""
    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

        with pytest.raises(httpx.TimeoutException):
            await provider.search("inception")


@pytest.mark.asyncio
async def test_search_handles_http_error(provider):
    """测试 search 方法处理 HTTP 错误"""
    mock_response = MagicMock()
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Not Found", request=MagicMock(), response=MagicMock(status_code=404)
    )

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        with pytest.raises(httpx.HTTPStatusError):
            await provider.search("inception")


@pytest.mark.asyncio
async def test_search_handles_invalid_json(provider):
    """测试 search 方法处理无效 JSON 响应"""
    mock_response = MagicMock()
    mock_response.json.side_effect = ValueError("Invalid JSON")
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        with pytest.raises(ValueError, match="BTDigg 响应解析失败"):
            await provider.search("inception")


@pytest.mark.asyncio
async def test_search_handles_empty_response(provider):
    """测试 search 方法处理空响应"""
    mock_response = MagicMock()
    mock_response.json.return_value = {}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        results = await provider.search("inception")

        assert isinstance(results, list)
        assert len(results) == 0


@pytest.mark.asyncio
async def test_search_handles_missing_result_key(provider):
    """测试 search 方法处理缺少 result 键的响应"""
    mock_response = MagicMock()
    mock_response.json.return_value = {"data": []}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        results = await provider.search("inception")

        assert isinstance(results, list)
        assert len(results) == 0


@pytest.mark.asyncio
async def test_search_uses_custom_timeout(provider):
    """测试 search 方法使用自定义超时"""
    mock_response = MagicMock()
    mock_response.json.return_value = {"result": []}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        await provider.search("inception", timeout=30.0)

        call_args = mock_client.get.call_args
        assert call_args.kwargs.get("timeout") == 30.0


# ========== 完整流程测试 ==========


@pytest.mark.asyncio
async def test_full_search_and_parse_flow(provider, sample_response):
    """测试完整的搜索和解析流程"""
    mock_response = MagicMock()
    mock_response.json.return_value = sample_response
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        # 搜索
        raw_results = await provider.search("inception")

        # 解析每个结果
        parsed_results = [provider.parse_result(r) for r in raw_results]

        # 验证结果
        assert len(parsed_results) == 5
        for result in parsed_results:
            assert result["provider"] == "btdigg"
            assert "title" in result
            assert "magnet_uri" in result
            assert "info_hash" in result
            assert "raw" in result
