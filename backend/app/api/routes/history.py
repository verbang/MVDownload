# 搜索历史路由

from fastapi import APIRouter

from app.api.errors import AppException, ErrorCode
from app.db.connection import db
from app.db.repositories.movie_repository import movie_repository
from app.db.repositories.resource_repository import resource_repository
from app.db.repositories.search_repository import search_repository

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/searches")
async def get_search_history() -> list[dict]:
    """获取搜索历史列表

    返回所有搜索会话，关联影片信息和资源统计。
    """
    try:
        sessions = await search_repository.get_all(limit=50)
        result = []

        for session in sessions:
            # 关联查询影片信息
            movie_info = None
            if session.get("movie_id"):
                movie_info = await movie_repository.get_by_id(session["movie_id"])

            # 统计资源数量
            all_resources = await resource_repository.get_by_session(session["id"])
            primary_count = sum(1 for r in all_resources if r.get("match_group") == "primary")
            possible_count = sum(1 for r in all_resources if r.get("match_group") == "possible")

            # 检查是否有下载任务
            download_rows = await db.fetchall(
                "SELECT id FROM download_tasks WHERE resource_id IN "
                "(SELECT id FROM resources WHERE session_id = ?)",
                (session["id"],),
            )
            has_download = len(download_rows) > 0

            result.append({
                "session_id": session["id"],
                "query_title": session["query_title"],
                "query_year": session["query_year"],
                "movie_title": movie_info["title"] if movie_info else None,
                "movie_poster_url": movie_info["poster_url"] if movie_info else None,
                "resource_count": len(all_resources),
                "primary_count": primary_count,
                "possible_count": possible_count,
                "has_download": has_download,
                "status": session["status"],
                "created_at": session["created_at"],
            })

        return result
    except AppException:
        raise
    except Exception as e:
        raise AppException(
            code=ErrorCode.DATABASE_ERROR,
            message=f"获取搜索历史失败: {e}",
            status_code=500,
        )


@router.get("/searches/{session_id}")
async def get_search_detail(session_id: str) -> dict:
    """获取搜索历史详情

    包含完整的会话信息、影片详情、关键词列表和资源分组。
    """
    try:
        # 获取搜索会话
        session = await search_repository.get_by_id(session_id)
        if not session:
            raise AppException(
                code=ErrorCode.DATABASE_ERROR,
                message=f"搜索会话不存在: {session_id}",
                status_code=404,
            )

        # 获取关联影片
        movie_info = None
        if session.get("movie_id"):
            movie_info = await movie_repository.get_by_id(session["movie_id"])

        # 获取资源并按分组归类
        primary_resources = await resource_repository.get_by_session(session_id, "primary")
        possible_resources = await resource_repository.get_by_session(session_id, "possible")

        # 解析关键词
        keywords = session.get("keywords") or []

        return {
            "session_id": session["id"],
            "query_title": session["query_title"],
            "query_year": session["query_year"],
            "status": session["status"],
            "movie": movie_info,
            "keywords": keywords,
            "resources": {
                "primary": primary_resources,
                "possible": possible_resources,
            },
            "created_at": session["created_at"],
            "completed_at": session.get("completed_at"),
        }
    except AppException:
        raise
    except Exception as e:
        raise AppException(
            code=ErrorCode.DATABASE_ERROR,
            message=f"获取搜索详情失败: {e}",
            status_code=500,
        )


@router.delete("/searches/{session_id}")
async def delete_search_history(session_id: str) -> dict:
    """删除搜索历史

    先删除关联资源，再删除搜索会话。
    """
    try:
        # 验证会话存在
        session = await search_repository.get_by_id(session_id)
        if not session:
            raise AppException(
                code=ErrorCode.DATABASE_ERROR,
                message=f"搜索会话不存在: {session_id}",
                status_code=404,
            )

        # 先删除关联资源
        await resource_repository.delete_by_session(session_id)

        # 再删除搜索会话
        await search_repository.delete(session_id)

        return {"session_id": session_id, "deleted": True}
    except AppException:
        raise
    except Exception as e:
        raise AppException(
            code=ErrorCode.DATABASE_ERROR,
            message=f"删除搜索历史失败: {e}",
            status_code=500,
        )
