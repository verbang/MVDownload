# 设置仓储

from datetime import datetime, timezone

from app.db.connection import db
from app.utils.masking import mask_secret


# 敏感字段列表
SECRET_KEYS = {"tmdb_access_token", "115_cookie"}


class SettingsRepository:
    """设置仓储类"""

    async def get(self, key: str, mask_secrets: bool = True) -> dict | None:
        """获取单个设置"""
        row = await db.fetchone(
            "SELECT key, value, is_secret, updated_at FROM settings WHERE key = ?",
            (key,),
        )
        if row is None:
            return None

        result = {
            "key": row["key"],
            "value": row["value"],
            "is_secret": bool(row["is_secret"]),
            "updated_at": row["updated_at"],
        }

        # 脱敏处理
        if mask_secrets and result["is_secret"]:
            result["value_preview"] = mask_secret(result["value"])
            result["value"] = None  # 不返回完整值

        return result

    async def get_all(self, mask_secrets: bool = True) -> list[dict]:
        """获取所有设置"""
        rows = await db.fetchall(
            "SELECT key, value, is_secret, updated_at FROM settings ORDER BY key"
        )

        results = []
        for row in rows:
            result = {
                "key": row["key"],
                "value": row["value"],
                "is_secret": bool(row["is_secret"]),
                "updated_at": row["updated_at"],
            }

            # 脱敏处理
            if mask_secrets and result["is_secret"]:
                result["value_preview"] = mask_secret(result["value"])
                result["value"] = None

            results.append(result)

        return results

    async def set(self, key: str, value: str, is_secret: bool = False) -> dict:
        """设置配置值"""
        now = datetime.now(timezone.utc).isoformat()

        # 检查是否已存在
        existing = await db.fetchone(
            "SELECT key FROM settings WHERE key = ?", (key,)
        )

        if existing:
            # 更新
            await db.execute(
                "UPDATE settings SET value = ?, is_secret = ?, updated_at = ? WHERE key = ?",
                (value, int(is_secret), now, key),
            )
        else:
            # 插入
            await db.execute(
                "INSERT INTO settings (key, value, is_secret, updated_at) VALUES (?, ?, ?, ?)",
                (key, value, int(is_secret), now),
            )

        await db.commit()

        return {
            "key": key,
            "value": None,  # 不返回完整值
            "is_secret": is_secret,
            "updated_at": now,
        }

    async def set_many(self, settings: dict[str, str], secrets: set[str] | None = None) -> list[dict]:
        """批量设置配置"""
        secrets = secrets or SECRET_KEYS
        results = []

        for key, value in settings.items():
            is_secret = key in secrets
            result = await self.set(key, value, is_secret)
            results.append(result)

        return results

    async def delete(self, key: str) -> bool:
        """删除配置"""
        cursor = await db.execute("DELETE FROM settings WHERE key = ?", (key,))
        await db.commit()
        return cursor.rowcount > 0

    async def exists(self, key: str) -> bool:
        """检查配置是否存在"""
        row = await db.fetchone(
            "SELECT 1 FROM settings WHERE key = ?", (key,)
        )
        return row is not None


# 全局仓储实例
settings_repository = SettingsRepository()
