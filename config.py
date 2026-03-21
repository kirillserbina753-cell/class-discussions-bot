# config.py: чтение переменных окружения и настройки бота
from __future__ import annotations
import os
from pathlib import Path
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from aiogram import Dispatcher

from dotenv import load_dotenv

# Корень проекта (папка с config.py)
PROJECT_ROOT = Path(__file__).resolve().parent
# Загружаем переменные из .env в окружение
load_dotenv(PROJECT_ROOT / ".env")

# Токен бота (из .env или окружения)
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# ID администраторов (могут останавливать бота). В .env: BOT_ADMIN_IDS=123,456
_raw = os.getenv("BOT_ADMIN_IDS", "").strip()
ADMIN_IDS: list[int] = [int(x.strip()) for x in _raw.split(",") if x.strip().isdigit()]

# Ссылка на Dispatcher для остановки из обработчика (устанавливается в main.py)
_dispatcher: "Dispatcher | None" = None

def set_dispatcher(dp: "Dispatcher") -> None:
    global _dispatcher
    _dispatcher = dp

def get_dispatcher() -> "Dispatcher":
    if _dispatcher is None:
        raise RuntimeError("Dispatcher not set")
    return _dispatcher

# Пути к файлам
TOPICS_PATH: Path = PROJECT_ROOT / "topics.json"
DB_PATH: Path = PROJECT_ROOT / "bot.db"

# Форматы дискуссий
FORMAT_DISCUSSION = "discussion"
FORMAT_DEBATE = "debate"

# Тайминг по умолчанию (минуты)
TIMING_PREP = 1
TIMING_SPEECH = 2
TIMING_QUESTIONS = 1

# Комнаты для групп (каждая комната — отдельная «группа» в классе)
NUM_ROOMS = 8
