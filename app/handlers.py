# app/handlers.py: роутеры и обработчики команд и callback'ов
import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command

from config import TIMING_PREP, TIMING_SPEECH, TIMING_QUESTIONS, ADMIN_IDS, get_dispatcher
from app.db import (
    init_db,
    get_topic_stats,
    record_vote,
    set_user_last_topic,
    get_user_last_topic,
    get_all_topic_stats,
    get_total_votes,
)
from app.keyboards import (
    categories_keyboard,
    format_keyboard,
    rate_keyboard,
    back_only_keyboard,
    PREFIX_CATEGORY,
    PREFIX_FORMAT,
    CALLBACK_BACK_MENU,
    CALLBACK_STOP_BOT,
)
from app.texts import (
    WELCOME,
    HELP,
    NO_TOPICS_IN_CATEGORY,
    THANKS_VOTE,
    RATE_QUESTION,
    format_card,
    format_stats,
)
from app.logic import (
    load_topics,
    get_questions_for_topic,
    get_roles_and_rules,
    choose_topic_weighted,
    get_topic_info,
)

router = Router()
logger = logging.getLogger(__name__)


@router.message(CommandStart())
@router.message(Command("new"))
async def cmd_start_or_new(message: Message) -> None:
    """Команды /start и /new — приветствие и выбор категории."""
    user_id = message.from_user.id if message.from_user else None
    await message.answer(WELCOME, reply_markup=categories_keyboard(user_id), parse_mode="HTML")
    logger.info("User %s: start/new", message.from_user.id if message.from_user else None)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Команда /help."""
    await message.answer(HELP, parse_mode="HTML")


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    """Команда /stats — топ тем, топ категорий, всего оценок."""
    all_stats = await get_all_topic_stats()
    total = await get_total_votes()

    # Топ-3 темы по лайкам (уже отсортированы по up)
    top_topics: list[tuple[str, str, int]] = []
    for topic_id, up, _down in all_stats[:10]:
        info = get_topic_info(topic_id)
        if info:
            text, category = info
            top_topics.append((text, category, up))
            if len(top_topics) >= 3:
                break

    # Топ-3 категории по сумме лайков
    cat_totals: dict[str, int] = {}
    for topic_id, up, _down in all_stats:
        info = get_topic_info(topic_id)
        if info:
            _, cat = info
            cat_totals[cat] = cat_totals.get(cat, 0) + up
    top_categories = sorted(cat_totals.items(), key=lambda x: -x[1])[:3]

    text = format_stats(top_topics, top_categories, total)
    await message.answer(text, parse_mode="HTML")
    logger.info("User %s: stats", message.from_user.id if message.from_user else None)


@router.callback_query(F.data == CALLBACK_BACK_MENU)
async def callback_back_to_menu(callback: CallbackQuery) -> None:
    """Кнопка «Назад» — возврат к выбору категории."""
    user_id = callback.from_user.id if callback.from_user else None
    await callback.message.edit_text(
        WELCOME,
        reply_markup=categories_keyboard(user_id),
        parse_mode="HTML",
    )
    await callback.answer()
    logger.info("User %s: back to menu", callback.from_user.id if callback.from_user else None)


@router.callback_query(F.data == CALLBACK_STOP_BOT)
async def callback_stop_bot(callback: CallbackQuery) -> None:
    """Остановка бота (только для администраторов)."""
    user_id = callback.from_user.id if callback.from_user else None
    if user_id not in ADMIN_IDS:
        await callback.answer("Нет прав на остановку бота.", show_alert=True)
        return
    await callback.message.edit_text("🛑 Бот останавливается…")
    await callback.answer()
    get_dispatcher().stop_polling()
    logger.info("User %s requested bot stop", user_id)


@router.callback_query(F.data.startswith(PREFIX_CATEGORY))
async def callback_category(callback: CallbackQuery) -> None:
    """Выбор категории → показываем выбор формата."""
    category = callback.data.removeprefix(PREFIX_CATEGORY)
    topics = load_topics().get(category)
    if not topics:
        await callback.message.edit_text(NO_TOPICS_IN_CATEGORY)
        await callback.answer()
        return
    await callback.message.edit_text(
        f"Категория: <b>{category}</b>\n\nВыбери формат дискуссии:",
        reply_markup=format_keyboard(category),
        parse_mode="HTML",
    )
    await callback.answer()
    logger.info("User %s: category %s", callback.from_user.id, category)


@router.callback_query(F.data.startswith(PREFIX_FORMAT))
async def callback_format(callback: CallbackQuery) -> None:
    """Выбор формата → выбираем тему, отправляем карточку и кнопки оценки."""
    # fmt:discussion:Category или fmt:debate:Category
    rest = callback.data.removeprefix(PREFIX_FORMAT)
    if ":" not in rest:
        await callback.answer("Ошибка формата")
        return
    fmt, category = rest.split(":", 1)
    is_debate = fmt == "debate"
    format_name = "Дебаты (за/против)" if is_debate else "Обсуждение"

    user_id = callback.from_user.id if callback.from_user else 0
    last_topic = await get_user_last_topic(user_id)

    # Собираем статистику по темам категории
    all_stats = await get_all_topic_stats()
    topic_ids_in_cat = {t["id"] for t in load_topics().get(category, [])}
    topic_stats = {tid: (up, down) for tid, up, down in all_stats if tid in topic_ids_in_cat}

    topic = choose_topic_weighted(category, topic_stats, last_topic)
    if not topic:
        await callback.message.edit_text(NO_TOPICS_IN_CATEGORY)
        await callback.answer()
        return

    topic_id = topic["id"]
    topic_text = topic["text"]
    questions = get_questions_for_topic(topic_text, is_debate)
    roles, rules = get_roles_and_rules(is_debate)

    card = format_card(
        topic_text,
        format_name,
        questions,
        roles,
        rules,
        TIMING_PREP,
        TIMING_SPEECH,
        TIMING_QUESTIONS,
    )
    # Карточка и кнопки (👍 👎 Назад) в одном сообщении — кнопка «Назад» сразу видна
    text_with_rate = f"{card}\n\n{RATE_QUESTION}"
    await callback.message.edit_text(
        text_with_rate,
        reply_markup=rate_keyboard(topic_id),
        parse_mode="HTML",
    )

    await set_user_last_topic(user_id, topic_id)
    await callback.answer()
    logger.info("User %s: format %s, topic %s", user_id, fmt, topic_id)


@router.callback_query(F.data.startswith("like:"))
async def callback_like(callback: CallbackQuery) -> None:
    """Оценка 👍."""
    topic_id = callback.data.removeprefix("like:")
    await record_vote(topic_id, is_like=True)
    await callback.message.edit_text(THANKS_VOTE, reply_markup=back_only_keyboard())
    await callback.answer()
    logger.info("User %s: like %s", callback.from_user.id, topic_id)


@router.callback_query(F.data.startswith("dislike:"))
async def callback_dislike(callback: CallbackQuery) -> None:
    """Оценка 👎."""
    topic_id = callback.data.removeprefix("dislike:")
    await record_vote(topic_id, is_like=False)
    await callback.message.edit_text(THANKS_VOTE, reply_markup=back_only_keyboard())
    await callback.answer()
    logger.info("User %s: dislike %s", callback.from_user.id, topic_id)
