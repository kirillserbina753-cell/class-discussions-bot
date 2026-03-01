# main.py: точка входа, запуск long polling
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, TOPICS_PATH, set_dispatcher
from app.db import init_db
from app.handlers import router
from app.texts import ERROR_TOPICS_FILE, ERROR_NO_TOKEN
from app.logic import load_topics

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


def check_setup() -> None:
    """Проверка наличия токена и topics.json перед запуском."""
    if not BOT_TOKEN:
        logger.error(ERROR_NO_TOKEN)
        sys.exit(1)
    try:
        load_topics()
    except FileNotFoundError:
        logger.error("%s Путь: %s", ERROR_TOPICS_FILE, TOPICS_PATH)
        sys.exit(1)
    except Exception as e:
        logger.error("%s %s", ERROR_TOPICS_FILE, e)
        sys.exit(1)


async def main() -> None:
    check_setup()
    await init_db()
    bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
    dp = Dispatcher()
    set_dispatcher(dp)
    dp.include_router(router)
    logger.info("Бот запущен (long polling)")
    await dp.start_polling(bot)
    logger.info("Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())
