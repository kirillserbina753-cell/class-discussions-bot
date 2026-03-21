# app/timer_room.py: активные таймеры по комнатам (отмена / досрочное завершение)
from __future__ import annotations

import asyncio
from typing import Any

# room_id -> состояние таймера
_active: dict[int, dict[str, Any]] = {}


def register(
    room_id: int,
    *,
    cancel_event: asyncio.Event,
    end_early_event: asyncio.Event,
    task: asyncio.Task[Any],
    control_chat_id: int | None = None,
    control_message_id: int | None = None,
) -> None:
    _active[room_id] = {
        "cancel": cancel_event,
        "end_early": end_early_event,
        "task": task,
        "control_chat_id": control_chat_id,
        "control_message_id": control_message_id,
    }


def get_state(room_id: int) -> dict[str, Any] | None:
    return _active.get(room_id)


def clear(room_id: int) -> None:
    _active.pop(room_id, None)
