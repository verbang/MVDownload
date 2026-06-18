# 数据库迁移管理

from datetime import datetime, timezone

from app.db.connection import Database, db


# 迁移定义：每个迁移包含版本号和 SQL 语句
MIGRATIONS: list[dict] = [
    {
        "version": 1,
        "name": "init_migration_history",
        "sql": """
            CREATE TABLE IF NOT EXISTS migration_history (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TEXT NOT NULL
            );
        """,
    },
    {
        "version": 2,
        "name": "init_settings",
        "sql": """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                is_secret INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );
        """,
    },
    {
        "version": 3,
        "name": "init_movies",
        "sql": """
            CREATE TABLE IF NOT EXISTS movies (
                id TEXT PRIMARY KEY,
                tmdb_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                original_title TEXT,
                localized_title TEXT,
                year INTEGER,
                poster_url TEXT,
                overview TEXT,
                raw_json TEXT,
                created_at TEXT NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_movies_tmdb_id ON movies(tmdb_id);
        """,
    },
    {
        "version": 4,
        "name": "init_search_sessions",
        "sql": """
            CREATE TABLE IF NOT EXISTS search_sessions (
                id TEXT PRIMARY KEY,
                query_title TEXT NOT NULL,
                query_year INTEGER,
                movie_id TEXT,
                status TEXT NOT NULL DEFAULT 'identifying',
                keywords_json TEXT,
                error_message TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (movie_id) REFERENCES movies(id)
            );
            CREATE INDEX IF NOT EXISTS idx_search_sessions_created_at ON search_sessions(created_at);
        """,
    },
    {
        "version": 5,
        "name": "init_resources",
        "sql": """
            CREATE TABLE IF NOT EXISTS resources (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                provider TEXT NOT NULL,
                title TEXT NOT NULL,
                magnet_uri TEXT NOT NULL,
                info_hash TEXT NOT NULL,
                size_bytes INTEGER,
                seeders INTEGER,
                files_json TEXT,
                tags_json TEXT,
                match_group TEXT NOT NULL,
                score_total REAL,
                score_breakdown_json TEXT,
                score_reasons_json TEXT,
                detail_url TEXT,
                raw_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES search_sessions(id)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_resources_session_info_hash ON resources(session_id, info_hash);
            CREATE INDEX IF NOT EXISTS idx_resources_session_id ON resources(session_id);
            CREATE INDEX IF NOT EXISTS idx_resources_match_group ON resources(match_group);
        """,
    },
    {
        "version": 6,
        "name": "init_download_tasks",
        "sql": """
            CREATE TABLE IF NOT EXISTS download_tasks (
                id TEXT PRIMARY KEY,
                resource_id TEXT NOT NULL,
                movie_id TEXT,
                provider TEXT NOT NULL DEFAULT '115',
                provider_task_id TEXT,
                save_dir TEXT,
                status TEXT NOT NULL DEFAULT 'submitted',
                progress REAL DEFAULT 0,
                file_name TEXT,
                size_bytes INTEGER,
                error_message TEXT,
                last_raw_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (resource_id) REFERENCES resources(id),
                FOREIGN KEY (movie_id) REFERENCES movies(id)
            );
            CREATE INDEX IF NOT EXISTS idx_download_tasks_resource_id ON download_tasks(resource_id);
            CREATE INDEX IF NOT EXISTS idx_download_tasks_movie_id ON download_tasks(movie_id);
            CREATE INDEX IF NOT EXISTS idx_download_tasks_updated_at ON download_tasks(updated_at);
            CREATE INDEX IF NOT EXISTS idx_download_tasks_status ON download_tasks(status);
        """,
    },
    {
        "version": 7,
        "name": "make_download_resource_id_nullable",
        "sql": """
            CREATE TABLE IF NOT EXISTS download_tasks_new (
                id TEXT PRIMARY KEY,
                resource_id TEXT,
                movie_id TEXT,
                provider TEXT NOT NULL DEFAULT '115',
                provider_task_id TEXT,
                save_dir TEXT,
                status TEXT NOT NULL DEFAULT 'submitted',
                progress REAL DEFAULT 0,
                file_name TEXT,
                size_bytes INTEGER,
                error_message TEXT,
                last_raw_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (movie_id) REFERENCES movies(id)
            );
            INSERT OR IGNORE INTO download_tasks_new SELECT * FROM download_tasks;
            DROP TABLE IF EXISTS download_tasks;
            ALTER TABLE download_tasks_new RENAME TO download_tasks;
            CREATE INDEX IF NOT EXISTS idx_download_tasks_resource_id ON download_tasks(resource_id);
            CREATE INDEX IF NOT EXISTS idx_download_tasks_movie_id ON download_tasks(movie_id);
            CREATE INDEX IF NOT EXISTS idx_download_tasks_updated_at ON download_tasks(updated_at);
            CREATE INDEX IF NOT EXISTS idx_download_tasks_status ON download_tasks(status);
        """,
    },
]


async def get_current_version(database: Database | None = None) -> int:
    """获取当前数据库版本"""
    conn = database or db
    try:
        row = await conn.fetchone(
            "SELECT MAX(version) as version FROM migration_history"
        )
        if row and row["version"]:
            return row["version"]
        return 0
    except Exception:
        # migration_history 表可能不存在
        return 0


async def run_migrations(database: Database | None = None) -> list[str]:
    """执行所有待执行的迁移"""
    conn = database or db
    current_version = await get_current_version(conn)
    applied = []

    for migration in MIGRATIONS:
        if migration["version"] > current_version:
            # 分割 SQL 语句并逐条执行
            statements = [
                stmt.strip()
                for stmt in migration["sql"].split(";")
                if stmt.strip()
            ]
            for stmt in statements:
                await conn.execute(stmt)

            # 记录迁移历史
            now = datetime.now(timezone.utc).isoformat()
            await conn.execute(
                "INSERT INTO migration_history (version, name, applied_at) VALUES (?, ?, ?)",
                (migration["version"], migration["name"], now),
            )

            await conn.commit()
            applied.append(f"v{migration['version']}: {migration['name']}")

    return applied


async def init_database() -> None:
    """初始化数据库"""
    await db.connect()
    applied = await run_migrations()
    if applied:
        print(f"已应用迁移: {', '.join(applied)}")
