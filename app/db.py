# app/db.py: инициализация БД, работа со статистикой и last_topic
import aiosqlite
from pathlib import Path
from typing import Optional

from config import DB_PATH

# Таблицы: topic_stats (topic_id, up, down), user_last_topic (user_id, topic_id)


async def init_db() -> None:
    """Создаёт таблицы, если их нет."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS topic_stats (
                topic_id TEXT PRIMARY KEY,
                up INTEGER NOT NULL DEFAULT 0,
                down INTEGER NOT NULL DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_last_topic (
                user_id INTEGER PRIMARY KEY,
                topic_id TEXT NOT NULL
            )
        """)
        await db.commit()


async def get_topic_stats(topic_id: str) -> tuple[int, int]:
    """Возвращает (up, down) для темы."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT up, down FROM topic_stats WHERE topic_id = ?", (topic_id,)
        ) as cur:
            row = await cur.fetchone()
    if row is None:
        return 0, 0
    return row["up"], row["down"]


async def record_vote(topic_id: str, is_like: bool) -> None:
    """Записывает оценку 👍 или 👎 по теме."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO topic_stats (topic_id, up, down) VALUES (?, 0, 0)
            ON CONFLICT(topic_id) DO NOTHING
            """,
            (topic_id,),
        )
        if is_like:
            await db.execute(
                "UPDATE topic_stats SET up = up + 1 WHERE topic_id = ?", (topic_id,)
            )
        else:
            await db.execute(
                "UPDATE topic_stats SET down = down + 1 WHERE topic_id = ?", (topic_id,)
            )
        await db.commit()


async def set_user_last_topic(user_id: int, topic_id: str) -> None:
    """Сохраняет последнюю выданную тему пользователю (чтобы не повторять)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO user_last_topic (user_id, topic_id) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET topic_id = excluded.topic_id
            """,
            (user_id, topic_id),
        )
        await db.commit()


async def get_user_last_topic(user_id: int) -> Optional[str]:
    """Возвращает topic_id последней выданной темы пользователю."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT topic_id FROM user_last_topic WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
    return row["topic_id"] if row else None


async def get_all_topic_stats() -> list[tuple[str, int, int]]:
    """Возвращает список (topic_id, up, down) для всех тем со статистикой."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT topic_id, up, down FROM topic_stats ORDER BY up DESC"
        ) as cur:
            rows = await cur.fetchall()
    return [(r["topic_id"], r["up"], r["down"]) for r in rows]


async def get_total_votes() -> int:
    """Общее количество оценок (up + down)."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COALESCE(SUM(up + down), 0) AS total FROM topic_stats"
        ) as cur:
            row = await cur.fetchone()
    return row[0] if row else 0
