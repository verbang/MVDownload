#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BTDigg 探针脚本

用于验证 BTDigg 当前可访问性和响应格式。
测试首页连通性与 JSON 搜索 API，解析响应结构并保存原始响应用作 fixture。

用法:
    python backend/scripts/probe_btdigg.py
"""

import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

# --- 常量 ---

BTDIGG_BASE_URL = "https://btdig.com"
SEARCH_KEYWORD = "Inception 2010"
SEARCH_URL = f"{BTDIGG_BASE_URL}/search?q={SEARCH_KEYWORD.replace(' ', '+')}&fmt=json"
PROBE_TIMEOUT = 15  # 探针用更长超时

# fixture 保存路径
FIXTURE_DIR = Path(__file__).parent.parent / "tests" / "fixtures" / "btdigg"
FIXTURE_FILE = FIXTURE_DIR / "sample_search_response.json"


def format_size(size_bytes: int | float | str | None) -> str:
    """将字节数格式化为人类可读的大小"""
    if size_bytes is None:
        return "未知"
    try:
        size = int(size_bytes)
    except (ValueError, TypeError):
        return str(size_bytes)

    if size < 1024:
        return f"{size} bytes"
    elif size < 1024 ** 2:
        return f"{size / 1024:.1f} KB"
    elif size < 1024 ** 3:
        return f"{size / 1024 ** 2:.1f} MB"
    else:
        return f"{size / 1024 ** 3:.1f} GB ({size} bytes)"


def truncate(text: str, max_len: int = 500) -> str:
    """截断文本，超过 max_len 则附加省略提示"""
    if len(text) <= max_len:
        return text
    return text[:max_len] + f"\n... (共 {len(text)} 字符，已截断)"


async def probe_homepage(client: httpx.AsyncClient) -> dict:
    """测试 BTDigg 首页可访问性"""
    result = {
        "url": BTDIGG_BASE_URL,
        "accessible": False,
        "status_code": None,
        "elapsed": None,
        "error": None,
    }

    start = time.monotonic()
    try:
        resp = await client.get(BTDIGG_BASE_URL)
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["status_code"] = resp.status_code
        result["accessible"] = resp.status_code < 400
    except httpx.TimeoutException:
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["error"] = "请求超时"
    except httpx.ConnectError as exc:
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["error"] = f"连接失败: {exc}"
    except Exception as exc:
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["error"] = f"未知错误: {type(exc).__name__}: {exc}"

    return result


async def probe_search_api(client: httpx.AsyncClient) -> dict:
    """测试 BTDigg JSON 搜索 API"""
    result = {
        "url": SEARCH_URL,
        "success": False,
        "status_code": None,
        "elapsed": None,
        "result_count": 0,
        "json_data": None,
        "error": None,
        "raw_text": None,
    }

    start = time.monotonic()
    try:
        resp = await client.get(SEARCH_URL)
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["status_code"] = resp.status_code

        if resp.status_code >= 400:
            result["error"] = f"HTTP {resp.status_code}"
            result["raw_text"] = resp.text[:500]
            return result

        # 尝试解析 JSON
        try:
            data = resp.json()
            result["json_data"] = data
            result["success"] = True

            # 提取 result 数组
            if isinstance(data, dict) and "result" in data:
                results = data["result"]
                if isinstance(results, list):
                    result["result_count"] = len(results)
            elif isinstance(data, list):
                result["result_count"] = len(data)
        except json.JSONDecodeError:
            result["error"] = "JSON 解析失败"
            result["raw_text"] = resp.text[:500]

    except httpx.TimeoutException:
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["error"] = "请求超时"
    except httpx.ConnectError as exc:
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["error"] = f"连接失败: {exc}"
    except Exception as exc:
        result["elapsed"] = round(time.monotonic() - start, 1)
        result["error"] = f"未知错误: {type(exc).__name__}: {exc}"

    return result


def extract_info_hash(magnet: str | None) -> str | None:
    """从 magnet URI 中提取 info_hash"""
    if not magnet:
        return None
    marker = "btih:"
    idx = magnet.find(marker)
    if idx == -1:
        return None
    hash_part = magnet[idx + len(marker):]
    # 截断到下一个 & 或末尾
    amp_idx = hash_part.find("&")
    if amp_idx != -1:
        hash_part = hash_part[:amp_idx]
    return hash_part if len(hash_part) >= 40 else hash_part


def print_report(
    homepage: dict,
    search: dict,
    now_str: str,
) -> None:
    """输出格式化的探针报告"""
    print("=== BTDigg 探针 ===")
    print(f"日期: {now_str}")
    print()

    # --- 首页可访问性 ---
    print("--- 首页可访问性 ---")
    print(f"URL: {homepage['url']}")
    status = "可访问" if homepage["accessible"] else "不可访问"
    print(f"状态: {status}")
    if homepage["status_code"] is not None:
        print(f"HTTP 状态码: {homepage['status_code']}")
    if homepage["elapsed"] is not None:
        print(f"响应时间: {homepage['elapsed']}s")
    if homepage["error"]:
        print(f"错误: {homepage['error']}")
    print()

    # --- JSON 搜索 API ---
    print("--- JSON 搜索 API ---")
    print(f"URL: {search['url']}")
    status = "成功" if search["success"] else "失败"
    print(f"状态: {status}")
    if search["status_code"] is not None:
        print(f"HTTP 状态码: {search['status_code']}")
    if search["elapsed"] is not None:
        print(f"响应时间: {search['elapsed']}s")
    print(f"结果数量: {search['result_count']}")
    if search["error"]:
        print(f"错误: {search['error']}")
    print()

    # --- 第一条结果解析 ---
    json_data = search.get("json_data")
    results_list = None
    if isinstance(json_data, dict) and isinstance(json_data.get("result"), list):
        results_list = json_data["result"]
    elif isinstance(json_data, list):
        results_list = json_data

    if results_list and len(results_list) > 0:
        first = results_list[0]
        print("--- 第一条结果解析 ---")
        print(f"标题: {first.get('title', 'N/A')}")

        magnet = first.get("magnet")
        print(f"magnet: {magnet if magnet else 'N/A'}")

        info_hash = first.get("info_hash") or extract_info_hash(magnet)
        hash_len = len(info_hash) if info_hash else 0
        print(f"info_hash: {info_hash} ({hash_len}字符)" if info_hash else "info_hash: N/A")

        size = first.get("size")
        print(f"大小: {format_size(size)}")

        print(f"做种数: {first.get('seeders', 'N/A')}")
        print(f"详情页: {first.get('url', 'N/A')}")
        print()

    # --- 响应字段清单 ---
    if results_list and len(results_list) > 0:
        print("--- 响应字段清单 ---")
        print(f"result: list ({len(results_list)} 条)")
        keys = list(results_list[0].keys())
        print(f"  每条包含字段: {keys}")
        print()

    # --- 原始响应预览（JSON 解析失败时） ---
    if search.get("raw_text"):
        print("--- 原始响应预览 ---")
        print(truncate(search["raw_text"]))
        print()

    # --- 结论 ---
    print("=== 结论 ===")
    homepage_ok = homepage["accessible"]
    api_ok = search["success"]
    print(f"BTDigg 可访问性: {'可用' if homepage_ok else '不可用'}")
    print(f"JSON API: {'正常' if api_ok else '异常'}")

    if api_ok and results_list and len(results_list) > 0:
        first_keys = list(results_list[0].keys())
        print(f"响应格式: dict 包含 result 数组, 每条包含 {len(first_keys)} 个字段: {first_keys}")
    elif api_ok:
        print("响应格式: JSON 解析成功但无 result 数组")
    else:
        print("响应格式: 无法获取")

    remarks = []
    if not homepage_ok:
        remarks.append("首页不可访问，可能被封锁或服务不可用")
    if not api_ok:
        remarks.append("JSON API 不可用，检查网络或服务状态")
    if api_ok and search["result_count"] == 0:
        remarks.append("API 返回空结果，可能是关键词无匹配或响应格式变更")
    if not remarks:
        remarks.append("一切正常")

    print(f"备注: {'; '.join(remarks)}")


async def save_fixture(json_data: dict | list | None, now_str: str) -> None:
    """保存原始 JSON 响应到 fixture 文件"""
    if json_data is None:
        print(f"\n[跳过] 无有效 JSON 数据，未保存 fixture: {FIXTURE_FILE}")
        return

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    fixture_content = {
        "_comment": f"BTDigg 搜索 '{SEARCH_KEYWORD}' 的原始响应，由 probe_btdigg.py 生成",
        "_generated_at": now_str,
    }

    # 保留原始数据结构
    if isinstance(json_data, dict):
        fixture_content.update(json_data)
    else:
        fixture_content["data"] = json_data

    with open(FIXTURE_FILE, "w", encoding="utf-8") as f:
        json.dump(fixture_content, f, ensure_ascii=False, indent=2)

    print(f"\n[已保存] 原始响应已写入: {FIXTURE_FILE}")


async def main() -> None:
    """探针主流程"""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    headers = {
        "User-Agent": "MVDownload-Probe/1.0",
        "Accept": "text/html,application/json",
    }

    async with httpx.AsyncClient(
        timeout=PROBE_TIMEOUT,
        follow_redirects=True,
        headers=headers,
    ) as client:
        # 并发执行首页和搜索 API 测试
        homepage_task = probe_homepage(client)
        search_task = probe_search_api(client)

        homepage, search = await asyncio.gather(homepage_task, search_task)

    # 输出报告
    print_report(homepage, search, now_str)

    # 保存 fixture
    await save_fixture(search.get("json_data"), now_str)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n已中断")
        sys.exit(1)
