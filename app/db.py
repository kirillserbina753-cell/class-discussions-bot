# app/db.py: инициализация БД, работа со статистикой и last_topic
import aiosqlite
from pathlib import Path
from typing import Optional

from config import DB_PATH
from app.rooms import ROLE_ORDER, ROLE_EXTRA

# Таблицы: topic_stats, user_last_topic, room_members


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
        await db.execute("""
            CREATE TABLE IF NOT EXISTS room_members (
                room_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                display_name TEXT,
                role_key TEXT NOT NULL,
                joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (room_id, user_id)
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


async def join_room(
    room_id: int,
    user_id: int,
    chat_id: int,
    display_name: str,
) -> str:
    """
    Пользователь переходит в комнату (покидает предыдущую).
    Роль по порядку входа: ведущий → за → против → секретарь → доп. участник.
    Возвращает role_key.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM room_members WHERE user_id = ?", (user_id,))
        async with db.execute(
            "SELECT COUNT(*) FROM room_members WHERE room_id = ?", (room_id,)
        ) as cur:
            row = await cur.fetchone()
        n = row[0] if row else 0
        if n < len(ROLE_ORDER):
            role_key = ROLE_ORDER[n]
        else:
            role_key = ROLE_EXTRA
        await db.execute(
            """
            INSERT INTO room_members (room_id, user_id, chat_id, display_name, role_key)
            VALUES (?, ?, ?, ?, ?)
            """,
            (room_id, user_id, chat_id, display_name, role_key),
        )
        await db.commit()
    return role_key


async def get_user_room_info(user_id: int) -> Optional[tuple[int, str]]:
    """(room_id, role_key) или None."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT room_id, role_key FROM room_members WHERE user_id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
    if row is None:
        return None
    return row["room_id"], row["role_key"]


async def update_member_chat_id(user_id: int, chat_id: int) -> None:
    """Обновить chat_id (если пользователь сменил чат)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE room_members SET chat_id = ? WHERE user_id = ?",
            (chat_id, user_id),
        )
        await db.commit()


async def get_room_member_chat_ids(room_id: int) -> list[int]:
    """Все chat_id участников комнаты (для рассылки таймера)."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT chat_id FROM room_members WHERE room_id = ?",
            (room_id,),
        ) as cur:
            rows = await cur.fetchall()
    return [r[0] for r in rows]


async def is_user_leading_in_room(user_id: int, room_id: int) -> bool:
    """Ведущий в указанной комнате."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """
            SELECT 1 FROM room_members
            WHERE user_id = ? AND room_id = ? AND role_key = 'leading'
            """,
            (user_id, room_id),
        ) as cur:
            row = await cur.fetchone()
    return row is not None


async def get_total_votes() -> int:
    """Общее количество оценок (up + down)."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COALESCE(SUM(up + down), 0) AS total FROM topic_stats"
        ) as cur:
            row = await cur.fetchone()
    return row[0] if row else 0
