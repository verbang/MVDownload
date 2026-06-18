# 应用配置

import os
from pathlib import Path


class Settings:
    """应用配置"""

    # 项目名称
    PROJECT_NAME: str = "MVDownload"

    # API 版本
    API_VERSION: str = "0.1.0"

    # 数据库路径（支持环境变量覆盖，Docker 部署时使用）
    DATABASE_DIR: Path = Path(os.environ.get("DATABASE_PATH", str(Path(__file__).parent.parent.parent.parent / "data")))
    DATABASE_PATH: Path = DATABASE_DIR / "mvdownload.sqlite3"

    # CORS 配置（Docker 部署时前端通过 nginx 代理，允许 localhost:80）
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost",
        "http://localhost:80",
    ]

    # BTDigg 配置
    BTDIGG_BASE_URL: str = "https://btdig.com"
    BTDIGG_TIMEOUT_SECONDS: int = 10
    BTDIGG_MAX_RESULTS: int = 50

    def ensure_data_dir(self) -> None:
        """确保数据目录存在"""
        self.DATABASE_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
