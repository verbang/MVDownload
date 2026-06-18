# 设置路由

from fastapi import APIRouter

from app.db.repositories.settings_repository import settings_repository

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
async def get_settings() -> list[dict]:
    """获取所有设置"""
    return await settings_repository.get_all(mask_secrets=True)


@router.put("")
async def update_settings(settings: dict[str, str]) -> list[dict]:
    """批量更新设置"""
    # 敏感字段列表
    secrets = {"tmdb_access_token", "115_cookie"}

    results = await settings_repository.set_many(settings, secrets)
    return results
