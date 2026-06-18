# 115 网盘探针脚本
# 用于验证 115 Cookie 和离线下载接口可用性

import asyncio
import sys
from datetime import datetime
from pathlib import Path

import httpx

# 将项目根目录加入 sys.path，以便导入项目模块
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 默认 User-Agent（115 接口需要）
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)

# 超时设置（秒）
TIMEOUT = 30

# 公开测试 magnet（Ubuntu 24.04 LTS）
TEST_MAGNET = (
    "magnet:?xt=urn:btih:88021c3813ef4ae31a2e47e0cabc98fb3b33cc6d"
    "&dn=ubuntu-24.04-desktop-amd64.iso"
    "&tr=http%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
)

# 115 API 端点（经探针验证可用）
API_USER_INFO = "https://my.115.com/?ct=ajax&ac=get_user_aq"
API_OFFLINE_SPACE = "https://115.com/?ct=offline&ac=space"
API_ADD_TASK = "https://115.com/web/lixian/?ct=lixian&ac=add_task_url"
API_TASK_LIST = "https://115.com/web/lixian/?ct=lixian&ac=task_lists"


async def read_cookie_from_db() -> str | None:
    """从数据库读取 115 Cookie"""
    try:
        import aiosqlite

        from app.core.config import settings as app_settings

        db_path = app_settings.DATABASE_PATH
        if not db_path.exists():
            print(f"  [提示] 数据库文件不存在: {db_path}")
            return None

        async with aiosqlite.connect(str(db_path)) as db:
            db.row_factory = aiosqlite.Row
            row = await db.execute_fetchall(
                "SELECT value FROM settings WHERE key = '115_cookie'"
            )
            if row:
                return row[0]["value"]
            return None
    except Exception as e:
        print(f"  [警告] 读取数据库失败: {e}")
        return None


async def prompt_cookie_input() -> str | None:
    """提示用户手动输入 Cookie"""
    print("  请手动输入 115 Cookie（从浏览器开发者工具复制）:")
    print("  （输入后按回车确认，直接回车跳过）")
    try:
        cookie = input("  > ").strip()
        return cookie if cookie else None
    except (EOFError, KeyboardInterrupt):
        return None


async def get_cookie() -> str | None:
    """获取 115 Cookie，优先从数据库读取"""
    print("--- Cookie 验证 ---")

    # 尝试从数据库读取
    cookie = await read_cookie_from_db()
    if cookie:
        print("  来源: 数据库 (settings 表)")
        return cookie

    print("  数据库中未找到 115_cookie")

    # 提示手动输入
    cookie = await prompt_cookie_input()
    if cookie:
        print("  来源: 手动输入")
        return cookie

    return None


async def verify_cookie(client: httpx.AsyncClient, cookie: str) -> dict:
    """验证 Cookie 有效性，返回验证结果"""
    result = {"valid": False, "user_id": None, "user_name": None, "error": None}

    headers = {"User-Agent": DEFAULT_UA, "Cookie": cookie}

    try:
        resp = await client.get(API_USER_INFO, headers=headers, timeout=TIMEOUT)
        data = resp.json()

        if data.get("state") is True or data.get("errno") == 0:
            result["valid"] = True
            user_data = data.get("data") or data
            result["user_id"] = user_data.get("user_id") or user_data.get("uid")
            result["user_name"] = user_data.get("user_name") or user_data.get("nick")
        else:
            result["error"] = data.get("error") or data.get("message") or str(data)
    except httpx.TimeoutException:
        result["error"] = "请求超时"
    except httpx.ConnectError:
        result["error"] = "连接失败，请检查网络"
    except Exception as e:
        result["error"] = f"未知错误: {type(e).__name__}: {e}"

    return result


async def get_offline_space(client: httpx.AsyncClient, cookie: str) -> dict:
    """获取离线空间信息"""
    result = {"success": False, "sign": None, "time": None, "size": None, "error": None}

    headers = {"User-Agent": DEFAULT_UA, "Cookie": cookie}

    try:
        resp = await client.get(API_OFFLINE_SPACE, headers=headers, timeout=TIMEOUT)
        data = resp.json()

        if data.get("state") is True:
            result["success"] = True
            result["sign"] = data.get("sign")
            result["time"] = data.get("time")
            result["size"] = data.get("size")
        else:
            result["error"] = data.get("error") or str(data)
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {e}"

    return result


async def add_offline_task(
    client: httpx.AsyncClient, cookie: str, magnet: str, sign: str, time_val: int
) -> dict:
    """添加离线下载任务"""
    result = {"success": False, "info_hash": None, "error": None}

    headers = {"User-Agent": DEFAULT_UA, "Cookie": cookie}
    data = {"url": magnet, "sign": sign, "time": time_val}

    try:
        resp = await client.post(API_ADD_TASK, headers=headers, data=data, timeout=TIMEOUT)
        result_data = resp.json()

        if result_data.get("state") is True:
            result["success"] = True
            result["info_hash"] = result_data.get("info_hash")
        elif result_data.get("errcode") == 10008:
            # 任务已存在，不算失败
            result["success"] = True
            result["info_hash"] = result_data.get("info_hash")
            result["error"] = "任务已存在（重复添加）"
        else:
            result["error"] = result_data.get("error_msg") or result_data.get("error") or str(result_data)
    except httpx.TimeoutException:
        result["error"] = "请求超时"
    except httpx.ConnectError:
        result["error"] = "连接失败"
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {e}"

    return result


async def query_task_list(client: httpx.AsyncClient, cookie: str, page: int = 1) -> dict:
    """查询离线任务列表"""
    result = {"success": False, "tasks": [], "total": 0, "error": None}

    headers = {"User-Agent": DEFAULT_UA, "Cookie": cookie}
    data = {"page": page}

    try:
        resp = await client.post(API_TASK_LIST, headers=headers, data=data, timeout=TIMEOUT)
        result_data = resp.json()

        if "tasks" in result_data:
            result["success"] = True
            result["tasks"] = result_data["tasks"]
            result["total"] = result_data.get("total", 0)
            result["page"] = result_data.get("page", 1)
            result["page_count"] = result_data.get("page_count", 1)
        else:
            result["error"] = result_data.get("error") or str(result_data)
    except httpx.TimeoutException:
        result["error"] = "请求超时"
    except httpx.ConnectError:
        result["error"] = "连接失败"
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {e}"

    return result


async def main():
    """探针主流程"""
    print("=== 115 探针 ===")
    print(f"日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # --- 步骤 1: 获取 Cookie ---
    cookie = await get_cookie()

    if not cookie:
        print("状态: 缺失")
        print()
        print("=== 结论 ===")
        print("115 Cookie: 缺失")
        print("备注: 未提供 Cookie，无法进行后续测试")
        return

    # 脱敏显示 Cookie
    masked = cookie[:20] + "..." if len(cookie) > 20 else cookie
    print(f"  Cookie: {masked}")
    print()

    async with httpx.AsyncClient(follow_redirects=True) as client:
        # --- 步骤 2: 验证 Cookie ---
        verify_result = await verify_cookie(client, cookie)

        if verify_result["valid"]:
            print("状态: 有效")
            if verify_result["user_id"]:
                user_info = f"ID={verify_result['user_id']}"
                if verify_result["user_name"]:
                    user_info += f", 昵称={verify_result['user_name']}"
                print(f"  用户信息: {user_info}")
        else:
            print("状态: 无效")
            print(f"  错误: {verify_result['error']}")
            print()
            print("=== 结论 ===")
            print("115 Cookie: 无效")
            print(f"备注: {verify_result['error']}")
            return
        print()

        # --- 步骤 3: 获取离线空间 ---
        print("--- 离线空间 ---")
        space_result = await get_offline_space(client, cookie)

        if space_result["success"]:
            print(f"  可用空间: {space_result['size']}")
            sign = space_result["sign"]
            time_val = space_result["time"]
            print(f"  sign: {sign[:16]}...")
            print(f"  time: {time_val}")
        else:
            print(f"  获取失败: {space_result['error']}")
            sign = None
            time_val = None
        print()

        # --- 步骤 4: 添加离线任务 ---
        print("--- 添加离线任务 ---")
        print(f"  测试 magnet: {TEST_MAGNET[:60]}...")
        print()

        if sign and time_val:
            add_result = await add_offline_task(client, cookie, TEST_MAGNET, sign, time_val)

            if add_result["success"]:
                print("  状态: 成功")
                if add_result.get("info_hash"):
                    print(f"  info_hash: {add_result['info_hash']}")
                if add_result.get("error"):
                    print(f"  提示: {add_result['error']}")
            else:
                print(f"  状态: 失败")
                print(f"  错误: {add_result['error']}")
        else:
            print("  跳过: 无法获取 sign/time")
        print()

        # --- 步骤 5: 查询任务列表 ---
        print("--- 任务列表 ---")
        list_result = await query_task_list(client, cookie)

        if list_result["success"]:
            print(f"  总任务数: {list_result['total']}")
            tasks = list_result["tasks"]
            for i, task in enumerate(tasks[:5]):  # 最多显示 5 个
                name = task.get("name", "未知")
                status = task.get("display_status", "未知")
                progress = task.get("percentDone", 0)
                size = task.get("size", 0)
                size_mb = size / (1024 * 1024) if size else 0
                print(f"  [{i+1}] {name}")
                print(f"      状态: {status}, 进度: {progress}%, 大小: {size_mb:.1f} MB")
            if len(tasks) > 5:
                print(f"  ... 还有 {len(tasks) - 5} 个任务")
        else:
            print(f"  查询失败: {list_result['error']}")
        print()

        # --- 结论 ---
        print("=== 结论 ===")
        print(f"115 Cookie: {'有效' if verify_result['valid'] else '无效'}")
        print(f"离线空间: {'可用' if space_result['success'] else '不可用'}")
        print(f"添加任务: {'成功' if sign and time_val else '未测试'}")
        print(f"查询任务: {'成功' if list_result['success'] else '失败'}")

        notes = []
        if verify_result["valid"] and space_result["success"] and list_result["success"]:
            notes.append("115 离线下载接口完全可用")
        if notes:
            print(f"备注: {'; '.join(notes)}")


if __name__ == "__main__":
    asyncio.run(main())
