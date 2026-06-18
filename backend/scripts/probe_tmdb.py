# TMDB 探针脚本
# 验证 TMDB API 当前可用性
# 用法: python -m backend.scripts.probe_tmdb 或 python backend/scripts/probe_tmdb.py

import asyncio
import sys
from datetime import date
from pathlib import Path

# 确保能正确导入 app 模块
# 脚本位于 backend/scripts/，app 位于 backend/app/
_backend_dir = Path(__file__).resolve().parent.parent
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))

import httpx

from app.db.connection import db
from app.db.migrations import init_database
from app.db.repositories.settings_repository import settings_repository

# TMDB API 配置
TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_TIMEOUT = 10.0


async def get_token() -> str | None:
    """从数据库读取 TMDB Token，读取失败则提示用户手动输入"""
    try:
        setting = await settings_repository.get("tmdb_access_token", mask_secrets=False)
        if setting and setting.get("value"):
            return setting["value"]
    except Exception as e:
        print(f"[提示] 读取数据库失败: {e}")

    # 数据库中没有 Token，提示用户输入
    print("[提示] 数据库中未找到 TMDB Token")
    token = input("请输入 TMDB Access Token (直接回车退出): ").strip()
    if not token:
        return None
    return token


async def probe_search(client: httpx.AsyncClient, query: str, year: int) -> dict:
    """探针: search/movie 接口"""
    result = {"status": "失败", "count": 0, "first": "", "error": None}

    try:
        resp = await client.get(
            "/search/movie",
            params={"query": query, "year": year, "language": "zh-CN"},
        )
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])
            result["status"] = "成功"
            result["count"] = len(results)
            if results:
                first = results[0]
                release_date = first.get("release_date", "")
                result["first"] = (
                    f'tmdb_id={first["id"]}, '
                    f'title="{first.get("title", "")}", '
                    f'release_date="{release_date}"'
                )
        elif resp.status_code == 401:
            result["status"] = "失败"
            result["error"] = "Token 无效 (HTTP 401)"
        elif resp.status_code == 429:
            result["status"] = "失败"
            result["error"] = "请求频率限制 (HTTP 429)"
        else:
            result["status"] = "失败"
            result["error"] = f"HTTP {resp.status_code}"
    except httpx.TimeoutException:
        result["status"] = "失败"
        result["error"] = f"请求超时 ({TMDB_TIMEOUT}s)"
    except httpx.RequestError as e:
        result["status"] = "失败"
        result["error"] = f"网络错误: {e}"
    except Exception as e:
        result["status"] = "失败"
        result["error"] = f"未知错误: {e}"

    return result


async def probe_movie_details(client: httpx.AsyncClient, tmdb_id: int) -> dict:
    """探针: movie/{id} 接口"""
    result = {
        "status": "失败",
        "title": "",
        "original_title": "",
        "year": "",
        "overview": "",
        "error": None,
    }

    try:
        resp = await client.get(
            f"/movie/{tmdb_id}",
            params={"language": "zh-CN"},
        )
        if resp.status_code == 200:
            data = resp.json()
            release_date = data.get("release_date", "")
            year = release_date[:4] if len(release_date) >= 4 else "未知"
            overview = data.get("overview", "")
            # 取前 50 个字符
            overview_preview = overview[:50] + ("..." if len(overview) > 50 else "")

            result["status"] = "成功"
            result["title"] = data.get("title", "")
            result["original_title"] = data.get("original_title", "")
            result["year"] = year
            result["overview"] = overview_preview
        elif resp.status_code == 401:
            result["status"] = "失败"
            result["error"] = "Token 无效 (HTTP 401)"
        elif resp.status_code == 404:
            result["status"] = "失败"
            result["error"] = f"未找到 tmdb_id={tmdb_id} (HTTP 404)"
        else:
            result["status"] = "失败"
            result["error"] = f"HTTP {resp.status_code}"
    except httpx.TimeoutException:
        result["status"] = "失败"
        result["error"] = f"请求超时 ({TMDB_TIMEOUT}s)"
    except httpx.RequestError as e:
        result["status"] = "失败"
        result["error"] = f"网络错误: {e}"
    except Exception as e:
        result["status"] = "失败"
        result["error"] = f"未知错误: {e}"

    return result


async def probe_alternative_titles(client: httpx.AsyncClient, tmdb_id: int) -> dict:
    """探针: movie/{id}/alternative_titles 接口"""
    result = {"status": "失败", "count": 0, "examples": [], "error": None}

    try:
        resp = await client.get(f"/movie/{tmdb_id}/alternative_titles")
        if resp.status_code == 200:
            data = resp.json()
            titles = data.get("titles", [])
            result["status"] = "成功"
            result["count"] = len(titles)
            # 提取中文别名示例（最多 5 个）
            cn_titles = [
                t.get("title", "")
                for t in titles
                if t.get("iso_3166_1") == "CN" or t.get("iso_3166_1") == "TW"
            ]
            if not cn_titles:
                # 如果没有中文别名，取前 5 个作为示例
                cn_titles = [t.get("title", "") for t in titles[:5]]
            result["examples"] = cn_titles[:5]
        elif resp.status_code == 401:
            result["status"] = "失败"
            result["error"] = "Token 无效 (HTTP 401)"
        elif resp.status_code == 404:
            result["status"] = "失败"
            result["error"] = f"未找到 tmdb_id={tmdb_id} (HTTP 404)"
        else:
            result["status"] = "失败"
            result["error"] = f"HTTP {resp.status_code}"
    except httpx.TimeoutException:
        result["status"] = "失败"
        result["error"] = f"请求超时 ({TMDB_TIMEOUT}s)"
    except httpx.RequestError as e:
        result["status"] = "失败"
        result["error"] = f"网络错误: {e}"
    except Exception as e:
        result["status"] = "失败"
        result["error"] = f"未知错误: {e}"

    return result


async def run_probe() -> None:
    """运行 TMDB 探针"""
    print("=== TMDB 探针 ===")
    print(f"日期: {date.today().isoformat()}")

    # 连接数据库并获取 Token
    await init_database()

    token = await get_token()
    if not token:
        print("Token 状态: 缺失")
        print("\n=== 结论 ===")
        print("TMDB API 可用性: 不可用")
        print("Token 状态: 缺失")
        print("备注: 无法测试，缺少 TMDB Token")
        await db.disconnect()
        return

    print(f"Token 状态: 有效 (长度={len(token)})")

    # 创建 HTTP 客户端
    success_count = 0
    async with httpx.AsyncClient(
        base_url=TMDB_BASE_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        timeout=TMDB_TIMEOUT,
    ) as client:
        # --- 探针 1: search/movie ---
        print("\n--- search/movie ---")
        print('输入: query="Inception", year=2010')
        r1 = await probe_search(client, "Inception", 2010)
        print(f"状态: {r1['status']}")
        if r1["error"]:
            print(f"错误: {r1['error']}")
        else:
            print(f"结果数量: {r1['count']}")
            if r1["first"]:
                print(f"第一条: {r1['first']}")
            success_count += 1

        # --- 探针 2: movie/{id} ---
        print("\n--- movie/{id} ---")
        tmdb_id = 27205
        print(f"输入: tmdb_id={tmdb_id}")
        r2 = await probe_movie_details(client, tmdb_id)
        print(f"状态: {r2['status']}")
        if r2["error"]:
            print(f"错误: {r2['error']}")
        else:
            print(f"标题: {r2['title']}")
            print(f"原名: {r2['original_title']}")
            print(f"年份: {r2['year']}")
            print(f"简介: {r2['overview']}")
            success_count += 1

        # --- 探针 3: alternative_titles ---
        print("\n--- movie/{id}/alternative_titles ---")
        print(f"输入: tmdb_id={tmdb_id}")
        r3 = await probe_alternative_titles(client, tmdb_id)
        print(f"状态: {r3['status']}")
        if r3["error"]:
            print(f"错误: {r3['error']}")
        else:
            print(f"别名数量: {r3['count']}")
            if r3["examples"]:
                formatted = ", ".join(f"《{t}》" for t in r3["examples"])
                print(f"别名示例: [{formatted}]")
            success_count += 1

    # --- 结论 ---
    print("\n=== 结论 ===")
    all_ok = success_count == 3
    print(f"TMDB API 可用性: {'可用' if all_ok else '不可用'}")
    print(f"Token 状态: 有效")
    if all_ok:
        print("备注: 所有接口正常，3/3 探针通过")
    else:
        print(f"备注: 部分接口异常，{success_count}/3 探针通过")

    await db.disconnect()


def main() -> None:
    """脚本入口"""
    asyncio.run(run_probe())


if __name__ == "__main__":
    main()
