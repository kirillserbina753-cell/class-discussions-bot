# app/keyboards.py: inline-клавиатуры (категории, формат, оценка)
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.logic import get_categories
from app.texts import LIKE_CALLBACK, DISLIKE_CALLBACK

from config import ADMIN_IDS

PREFIX_CATEGORY = "cat:"
PREFIX_FORMAT = "fmt:"
CALLBACK_BACK_MENU = "back:menu"
CALLBACK_STOP_BOT = "stop:bot"


def categories_keyboard(user_id: int | None = None) -> InlineKeyboardMarkup:
    """Клавиатура выбора категории. Для админов добавляется кнопка «Остановить бота»."""
    builder = InlineKeyboardBuilder()
    for cat in get_categories():
        builder.button(text=cat, callback_data=f"{PREFIX_CATEGORY}{cat}")
    if user_id is not None and user_id in ADMIN_IDS:
        builder.button(text="🛑 Остановить бота", callback_data=CALLBACK_STOP_BOT)
    builder.adjust(2)  # по 2 кнопки в ряд (кнопка «Остановить» — отдельной строкой)
    return builder.as_markup()


def format_keyboard(category: str) -> InlineKeyboardMarkup:
    """Клавиатура выбора формата (Обсуждение / Дебаты) + Назад."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Обсуждение", callback_data=f"{PREFIX_FORMAT}discussion:{category}")
    builder.button(text="Дебаты (за/против)", callback_data=f"{PREFIX_FORMAT}debate:{category}")
    builder.button(text="◀️ Назад", callback_data=CALLBACK_BACK_MENU)
    builder.adjust(1)
    return builder.as_markup()


def rate_keyboard(topic_id: str) -> InlineKeyboardMarkup:
    """Кнопки 👍, 👎 и Назад к выбору темы."""
    builder = InlineKeyboardBuilder()
    builder.button(text="👍", callback_data=f"{LIKE_CALLBACK}:{topic_id}")
    builder.button(text="👎", callback_data=f"{DISLIKE_CALLBACK}:{topic_id}")
    builder.button(text="◀️ Назад к выбору темы", callback_data=CALLBACK_BACK_MENU)
    builder.adjust(2, 1)  # первые две в ряд, "Назад" — отдельной строкой
    return builder.as_markup()


def back_only_keyboard() -> InlineKeyboardMarkup:
    """Только кнопка «Назад» (после оценки темы)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад к выбору темы", callback_data=CALLBACK_BACK_MENU)
    return builder.as_markup()
