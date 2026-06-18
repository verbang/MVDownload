# 搜索 API 路由

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.errors import AppException, ErrorCode
from app.services.search_orchestration_service import search_orchestration_service

router = APIRouter(prefix="/searches", tags=["searches"])


@router.get("/providers")
async def list_providers() -> list[dict]:
    """获取可用的资源站列表"""
    return search_orchestration_service.get_available_providers()


class SearchRequest(BaseModel):
    """搜索请求"""
    query_title: str
    query_year: int | None = None
    tmdb_id: int | None = None
    provider_keys: list[str] | None = None


@router.post("")
async def create_search(request: SearchRequest) -> dict:
    """创建搜索会话并执行搜索

    完整流程：TMDB 识别 → 关键词生成 → 资源搜索 → 资源归一化 → 评分分组
    """
    try:
        result = await search_orchestration_service.execute_search(
            query_title=request.query_title,
            query_year=request.query_year,
            tmdb_id=request.tmdb_id,
            provider_keys=request.provider_keys,
        )
        return result
    except AppException:
        raise
    except Exception as e:
        raise AppException(
            code=ErrorCode.UNKNOWN_ERROR,
            message=f"搜索执行失败: {e}",
            status_code=500,
        )


@router.get("/{session_id}")
async def get_search_result(session_id: str) -> dict:
    """获取搜索会话详情"""
    try:
        return await search_orchestration_service.get_search_result(session_id)
    except AppException:
        raise
    except Exception as e:
        raise AppException(
            code=ErrorCode.DATABASE_ERROR,
            message=f"获取搜索结果失败: {e}",
            status_code=500,
        )
