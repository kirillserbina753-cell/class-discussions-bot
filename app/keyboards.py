# app/keyboards.py: inline-клавиатуры (комнаты, категории, формат, оценка, таймер)
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.logic import get_categories
from app.texts import LIKE_CALLBACK, DISLIKE_CALLBACK

from config import ADMIN_IDS, NUM_ROOMS

PREFIX_CATEGORY = "cat:"
PREFIX_FORMAT = "fmt:"
CALLBACK_BACK_MENU = "back:menu"
CALLBACK_STOP_BOT = "stop:bot"
PREFIX_ROOM = "room:"
CALLBACK_PICK_ROOMS = "pick:rooms"
# Таймер: t:room_id:seconds (60, 120, 180)
PREFIX_TIMER = "t:"
# Управление идущим таймером (только ведущий)
PREFIX_TIMER_STOP = "tstop:"  # отменить отсчёт
PREFIX_TIMER_END = "tend:"  # сразу «время вышло»


def rooms_keyboard() -> InlineKeyboardMarkup:
    """Выбор комнаты 1..NUM_ROOMS."""
    builder = InlineKeyboardBuilder()
    for n in range(1, NUM_ROOMS + 1):
        builder.button(text=f"Комната {n}", callback_data=f"{PREFIX_ROOM}{n}")
    builder.adjust(2)
    return builder.as_markup()


def categories_keyboard(user_id: int | None = None, show_change_room: bool = True) -> InlineKeyboardMarkup:
    """Клавиатура выбора категории. Для админов — «Остановить бота»."""
    builder = InlineKeyboardBuilder()
    for cat in get_categories():
        builder.button(text=cat, callback_data=f"{PREFIX_CATEGORY}{cat}")
    if show_change_room:
        builder.button(text="🚪 Сменить комнату", callback_data=CALLBACK_PICK_ROOMS)
    if user_id is not None and user_id in ADMIN_IDS:
        builder.button(text="🛑 Остановить бота", callback_data=CALLBACK_STOP_BOT)
    builder.adjust(2)
    return builder.as_markup()


def format_keyboard(category: str) -> InlineKeyboardMarkup:
    """Клавиатура выбора формата (Обсуждение / Дебаты) + Назад."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Обсуждение", callback_data=f"{PREFIX_FORMAT}discussion:{category}")
    builder.button(text="Дебаты (за/против)", callback_data=f"{PREFIX_FORMAT}debate:{category}")
    builder.button(text="◀️ Назад", callback_data=CALLBACK_BACK_MENU)
    builder.adjust(1)
    return builder.as_markup()


def rate_keyboard(
    topic_id: str,
    *,
    room_id: int | None = None,
    show_timer_for_leading: bool = False,
) -> InlineKeyboardMarkup:
    """👍 👎, Назад; для ведущего — таймер 1/2/3 мин."""
    builder = InlineKeyboardBuilder()
    builder.button(text="👍", callback_data=f"{LIKE_CALLBACK}:{topic_id}")
    builder.button(text="👎", callback_data=f"{DISLIKE_CALLBACK}:{topic_id}")
    builder.button(text="◀️ Назад к выбору темы", callback_data=CALLBACK_BACK_MENU)
    builder.adjust(2, 1)
    if show_timer_for_leading and room_id is not None:
        builder.button(text="⏱ 1 мин", callback_data=f"{PREFIX_TIMER}{room_id}:60")
        builder.button(text="⏱ 2 мин", callback_data=f"{PREFIX_TIMER}{room_id}:120")
        builder.button(text="⏱ 3 мин", callback_data=f"{PREFIX_TIMER}{room_id}:180")
        builder.adjust(3)
    return builder.as_markup()


def timer_control_keyboard(room_id: int) -> InlineKeyboardMarkup:
    """Во время идущего таймера — для ведущего."""
    builder = InlineKeyboardBuilder()
    builder.button(text="⏹ Остановить время", callback_data=f"{PREFIX_TIMER_STOP}{room_id}")
    builder.button(text="✅ Закончить время монолога", callback_data=f"{PREFIX_TIMER_END}{room_id}")
    builder.adjust(1)
    return builder.as_markup()


def back_only_keyboard() -> InlineKeyboardMarkup:
    """Только кнопка «Назад» (после оценки темы)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад к выбору темы", callback_data=CALLBACK_BACK_MENU)
    return builder.as_markup()
