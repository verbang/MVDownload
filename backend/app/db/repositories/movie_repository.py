# 影片仓储

import uuid
from datetime import datetime, timezone

from app.db.connection import db


class MovieRepository:
    """影片仓储类"""

    async def upsert(self, movie: dict) -> dict:
        """插入或更新影片（基于 tmdb_id）

        Args:
            movie: 影片数据字典，必须包含 tmdb_id 和 title

        Returns:
            插入或更新后的影片记录
        """
        now = datetime.now(timezone.utc).isoformat()
        tmdb_id = movie["tmdb_id"]

        existing = await db.fetchone(
            "SELECT id FROM movies WHERE tmdb_id = ?", (tmdb_id,)
        )

        if existing:
            # 更新
            await db.execute(
                """UPDATE movies
                SET title = ?, original_title = ?, localized_title = ?,
                    year = ?, poster_url = ?, overview = ?, raw_json = ?
                WHERE tmdb_id = ?""",
                (
                    movie.get("title", ""),
                    movie.get("original_title"),
                    movie.get("localized_title"),
                    movie.get("year"),
                    movie.get("poster_url"),
                    movie.get("overview"),
                    movie.get("raw_json"),
                    tmdb_id,
                ),
            )
            await db.commit()
            row = await db.fetchone(
                "SELECT * FROM movies WHERE tmdb_id = ?", (tmdb_id,)
            )
        else:
            # 插入
            movie_id = uuid.uuid4().hex
            await db.execute(
                """INSERT INTO movies
                (id, tmdb_id, title, original_title, localized_title,
                 year, poster_url, overview, raw_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    movie_id,
                    tmdb_id,
                    movie.get("title", ""),
                    movie.get("original_title"),
                    movie.get("localized_title"),
                    movie.get("year"),
                    movie.get("poster_url"),
                    movie.get("overview"),
                    movie.get("raw_json"),
                    now,
                ),
            )
            await db.commit()
            row = await db.fetchone("SELECT * FROM movies WHERE id = ?", (movie_id,))

        return self._row_to_dict(row) if row else {}

    async def get_by_tmdb_id(self, tmdb_id: int) -> dict | None:
        """按 TMDB ID 查询影片"""
        row = await db.fetchone(
            "SELECT * FROM movies WHERE tmdb_id = ?", (tmdb_id,)
        )
        return self._row_to_dict(row) if row else None

    async def get_by_id(self, movie_id: str) -> dict | None:
        """按本地 ID 查询影片"""
        row = await db.fetchone(
            "SELECT * FROM movies WHERE id = ?", (movie_id,)
        )
        return self._row_to_dict(row) if row else None

    @staticmethod
    def _row_to_dict(row) -> dict:
        """将数据库行转换为字典"""
        return {
            "id": row["id"],
            "tmdb_id": row["tmdb_id"],
            "title": row["title"],
            "original_title": row["original_title"],
            "localized_title": row["localized_title"],
            "year": row["year"],
            "poster_url": row["poster_url"],
            "overview": row["overview"],
            "raw_json": row["raw_json"],
            "created_at": row["created_at"],
        }


# 全局仓储实例
movie_repository = MovieRepository()
