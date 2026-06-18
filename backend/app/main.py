# FastAPI 主入口

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import (
    AppException,
    app_exception_handler,
    generic_exception_handler,
)
from app.api.routes import health, movies, settings, downloads, searches, history
from app.core.config import settings as app_settings
from app.db.migrations import init_database
from app.db.connection import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时
    app_settings.ensure_data_dir()
    await init_database()
    yield
    # 关闭时
    await db.disconnect()


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    app = FastAPI(
        title=app_settings.PROJECT_NAME,
        version=app_settings.API_VERSION,
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册异常处理器
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # 注册路由
    app.include_router(health.router, prefix="/api", tags=["health"])
    app.include_router(settings.router, prefix="/api")
    app.include_router(movies.router, prefix="/api")
    app.include_router(downloads.router, prefix="/api")
    app.include_router(searches.router, prefix="/api")
    app.include_router(history.router, prefix="/api")

    return app


app = create_app()
