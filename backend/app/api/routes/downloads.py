# 下载 API 路由

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.errors import AppException, ErrorCode
from app.services.download_service import download_service

router = APIRouter(prefix="/downloads", tags=["downloads"])


class SubmitTaskRequest(BaseModel):
    """提交下载任务请求"""
    magnet_uri: str
    save_dir: Optional[str] = None
    resource_id: Optional[str] = None
    movie_id: Optional[str] = None


@router.post("")
async def submit_download_task(request: SubmitTaskRequest) -> dict:
    """提交下载任务"""
    result = await download_service.submit_task(
        magnet_uri=request.magnet_uri,
        save_dir=request.save_dir,
        resource_id=request.resource_id,
        movie_id=request.movie_id,
    )
    return result


@router.get("")
async def list_download_tasks() -> list[dict]:
    """获取所有下载任务"""
    return await download_service.get_all_tasks()


@router.get("/{task_id}")
async def get_download_task(task_id: str) -> dict:
    """获取单个任务详情"""
    try:
        return await download_service.get_task(task_id)
    except ValueError as e:
        raise AppException(
            code=ErrorCode.UNKNOWN_ERROR,
            message=str(e),
            status_code=404,
        )


@router.post("/{task_id}/refresh")
async def refresh_download_task(task_id: str) -> dict:
    """刷新任务状态"""
    try:
        return await download_service.refresh_task(task_id)
    except ValueError as e:
        raise AppException(
            code=ErrorCode.UNKNOWN_ERROR,
            message=str(e),
            status_code=404,
        )


@router.delete("/{task_id}")
async def delete_download_task(task_id: str) -> dict:
    """删除下载任务"""
    deleted = await download_service.delete_task(task_id)
    if not deleted:
        raise AppException(
            code=ErrorCode.UNKNOWN_ERROR,
            message=f"任务 {task_id} 不存在",
            status_code=404,
        )
    return {"task_id": task_id, "deleted": True}
