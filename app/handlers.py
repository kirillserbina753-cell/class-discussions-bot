# app/handlers.py: роутеры и обработчики команд и callback'ов
import asyncio
import logging

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command

from config import TIMING_PREP, TIMING_SPEECH, TIMING_QUESTIONS, ADMIN_IDS, get_dispatcher
from app.db import (
    init_db,
    record_vote,
    set_user_last_topic,
    get_user_last_topic,
    get_all_topic_stats,
    get_total_votes,
    join_room,
    get_user_room_info,
    update_member_chat_id,
    get_room_member_chat_ids,
    is_user_leading_in_room,
)
from app.keyboards import (
    categories_keyboard,
    format_keyboard,
    rate_keyboard,
    back_only_keyboard,
    rooms_keyboard,
    timer_control_keyboard,
    PREFIX_CATEGORY,
    PREFIX_FORMAT,
    PREFIX_ROOM,
    PREFIX_TIMER,
    PREFIX_TIMER_STOP,
    PREFIX_TIMER_END,
    CALLBACK_BACK_MENU,
    CALLBACK_STOP_BOT,
    CALLBACK_PICK_ROOMS,
)
from app.texts import (
    WELCOME_ROOMS,
    HELP,
    NO_TOPICS_IN_CATEGORY,
    THANKS_VOTE,
    RATE_QUESTION,
    format_card,
    format_stats,
    main_after_room,
    TIMER_STARTED,
    TIMER_ENDED,
    TIMER_STOPPED,
    TIMER_NO_RIGHTS,
    TIMER_CONTROL_HINT,
    TIMER_CONTROL_DONE,
)
from app.logic import (
    load_topics,
    get_questions_for_topic,
    get_roles_and_rules,
    choose_topic_weighted,
    get_topic_info,
)
from app.rooms import role_title
from app import timer_room as timer_state

router = Router()
logger = logging.getLogger(__name__)


def _display_name(user) -> str:
    if not user:
        return "Участник"
    parts = [user.first_name or "", user.last_name or ""]
    return " ".join(p for p in parts if p).strip() or (user.username or "Участник")


async def _cancel_previous_room_timer(room_id: int) -> None:
    """Отменяет предыдущий таймер в комнате (если был)."""
    old = timer_state.get_state(room_id)
    if not old:
        return
    t = old.get("task")
    if t and not t.done():
        t.cancel()
        try:
            await t
        except asyncio.CancelledError:
            pass
    timer_state.clear(room_id)


async def _run_room_timer(
    bot: Bot,
    room_id: int,
    seconds: int,
    leading_chat_id: int,
) -> None:
    """
    Старт таймера всем в комнате + ведущему отдельное сообщение с кнопками управления.
    «Остановить время» — TIMER_STOPPED; «Закончить монолог» или окончание сна — TIMER_ENDED.
    """
    await _cancel_previous_room_timer(room_id)

    cancel_ev = asyncio.Event()
    end_ev = asyncio.Event()
    minutes = seconds // 60
    chat_ids = await get_room_member_chat_ids(room_id)
    text_start = TIMER_STARTED.format(minutes=minutes)

    for chat_id in chat_ids:
        try:
            await bot.send_message(chat_id, text_start, parse_mode="HTML")
        except Exception as e:
            logger.warning("send timer start to %s: %s", chat_id, e)

    control_mid: int | None = None
    try:
        msg = await bot.send_message(
            leading_chat_id,
            TIMER_CONTROL_HINT.format(minutes=minutes),
            reply_markup=timer_control_keyboard(room_id),
            parse_mode="HTML",
        )
        control_mid = msg.message_id
    except Exception as e:
        logger.warning("timer control message: %s", e)

    async def work() -> None:
        try:
            sleep_task = asyncio.create_task(asyncio.sleep(seconds))
            t_cancel = asyncio.create_task(cancel_ev.wait())
            t_end = asyncio.create_task(end_ev.wait())
            done, pending = await asyncio.wait(
                {sleep_task, t_cancel, t_end},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for p in pending:
                p.cancel()

            if cancel_ev.is_set():
                end_msg = TIMER_STOPPED
            else:
                end_msg = TIMER_ENDED.format(minutes=minutes)

            for chat_id in chat_ids:
                try:
                    await bot.send_message(chat_id, end_msg, parse_mode="HTML")
                except Exception as e:
                    logger.warning("send timer end to %s: %s", chat_id, e)
        except asyncio.CancelledError:
            logger.info("timer room %s cancelled", room_id)
            raise
        finally:
            if control_mid is not None:
                try:
                    await bot.edit_message_text(
                        TIMER_CONTROL_DONE,
                        chat_id=leading_chat_id,
                        message_id=control_mid,
                        reply_markup=None,
                    )
                except Exception:
                    pass
            # Сбрасываем состояние только для этого таймера (не затереть новый таймер в той же комнате)
            st_now = timer_state.get_state(room_id)
            if st_now and st_now.get("task") is asyncio.current_task():
                timer_state.clear(room_id)

    task = asyncio.create_task(work())
    timer_state.register(
        room_id,
        cancel_event=cancel_ev,
        end_early_event=end_ev,
        task=task,
        control_chat_id=leading_chat_id,
        control_message_id=control_mid,
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Старт: если уже в комнате — главное меню тем, иначе — выбор комнаты."""
    user = message.from_user
    user_id = user.id if user else None
    if user_id is None:
        return
    info = await get_user_room_info(user_id)
    if info:
        await update_member_chat_id(user_id, message.chat.id)
        room_id, role_key = info
        await message.answer(
            main_after_room(room_id, role_title(role_key)),
            reply_markup=categories_keyboard(user_id),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            WELCOME_ROOMS,
            reply_markup=rooms_keyboard(),
            parse_mode="HTML",
        )
    logger.info("User %s: start", user_id)


@router.message(Command("new"))
async def cmd_new(message: Message) -> None:
    """Заново выбрать комнату и тему."""
    await message.answer(
        WELCOME_ROOMS,
        reply_markup=rooms_keyboard(),
        parse_mode="HTML",
    )
    logger.info("User %s: new", message.from_user.id if message.from_user else None)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP, parse_mode="HTML")


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    all_stats = await get_all_topic_stats()
    total = await get_total_votes()
    top_topics: list[tuple[str, str, int]] = []
    for topic_id, up, _down in all_stats[:10]:
        info = get_topic_info(topic_id)
        if info:
            text, category = info
            top_topics.append((text, category, up))
            if len(top_topics) >= 3:
                break
    cat_totals: dict[str, int] = {}
    for topic_id, up, _down in all_stats:
        info = get_topic_info(topic_id)
        if info:
            _, cat = info
            cat_totals[cat] = cat_totals.get(cat, 0) + up
    top_categories = sorted(cat_totals.items(), key=lambda x: -x[1])[:3]
    text = format_stats(top_topics, top_categories, total)
    await message.answer(text, parse_mode="HTML")


@router.callback_query(F.data.startswith(PREFIX_ROOM))
async def callback_pick_room(callback: CallbackQuery) -> None:
    """Выбор комнаты → роль и меню категорий."""
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    try:
        room_id = int(callback.data.removeprefix(PREFIX_ROOM))
    except ValueError:
        await callback.answer("Ошибка")
        return
    role_key = await join_room(
        room_id,
        user.id,
        callback.message.chat.id,
        _display_name(user),
    )
    await callback.message.edit_text(
        main_after_room(room_id, role_title(role_key)),
        reply_markup=categories_keyboard(user.id),
        parse_mode="HTML",
    )
    await callback.answer(f"Комната {room_id}")
    logger.info("User %s joined room %s as %s", user.id, room_id, role_key)


@router.callback_query(F.data == CALLBACK_PICK_ROOMS)
async def callback_change_room(callback: CallbackQuery) -> None:
    """Сменить комнату — снова экран выбора."""
    await callback.message.edit_text(
        WELCOME_ROOMS,
        reply_markup=rooms_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith(PREFIX_TIMER))
async def callback_timer(callback: CallbackQuery) -> None:
    """Ведущий запускает таймер монолога 1/2/3 мин для всей комнаты."""
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    rest = callback.data.removeprefix(PREFIX_TIMER)
    parts = rest.split(":")
    if len(parts) != 2:
        await callback.answer("Ошибка")
        return
    try:
        room_id = int(parts[0])
        seconds = int(parts[1])
    except ValueError:
        await callback.answer("Ошибка")
        return
    if seconds not in (60, 120, 180):
        await callback.answer("Недопустимое время")
        return
    if not await is_user_leading_in_room(user.id, room_id):
        await callback.answer(TIMER_NO_RIGHTS, show_alert=True)
        return
    await callback.answer(f"Таймер: {seconds // 60} мин.")
    asyncio.create_task(
        _run_room_timer(callback.bot, room_id, seconds, callback.message.chat.id)
    )
    logger.info("User %s started timer %ss in room %s", user.id, seconds, room_id)


@router.callback_query(F.data.startswith(PREFIX_TIMER_STOP))
async def callback_timer_stop(callback: CallbackQuery) -> None:
    """Ведущий: остановить отсчёт без сигнала «время вышло»."""
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    try:
        room_id = int(callback.data.removeprefix(PREFIX_TIMER_STOP))
    except ValueError:
        await callback.answer("Ошибка")
        return
    if not await is_user_leading_in_room(user.id, room_id):
        await callback.answer(TIMER_NO_RIGHTS, show_alert=True)
        return
    st = timer_state.get_state(room_id)
    if not st:
        await callback.answer("Сейчас нет активного таймера.", show_alert=True)
        return
    st["cancel"].set()
    await callback.answer("Остановлено")


@router.callback_query(F.data.startswith(PREFIX_TIMER_END))
async def callback_timer_end_monologue(callback: CallbackQuery) -> None:
    """Ведущий: сразу завершить монолог (как «время вышло»)."""
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    try:
        room_id = int(callback.data.removeprefix(PREFIX_TIMER_END))
    except ValueError:
        await callback.answer("Ошибка")
        return
    if not await is_user_leading_in_room(user.id, room_id):
        await callback.answer(TIMER_NO_RIGHTS, show_alert=True)
        return
    st = timer_state.get_state(room_id)
    if not st:
        await callback.answer("Сейчас нет активного таймера.", show_alert=True)
        return
    st["end_early"].set()
    await callback.answer("Сигнал отправлен")


@router.callback_query(F.data == CALLBACK_BACK_MENU)
async def callback_back_to_menu(callback: CallbackQuery) -> None:
    """Назад к главному меню тем (с учётом комнаты)."""
    user = callback.from_user
    user_id = user.id if user else None
    if user_id is None:
        await callback.answer()
        return
    info = await get_user_room_info(user_id)
    if info:
        room_id, role_key = info
        await callback.message.edit_text(
            main_after_room(room_id, role_title(role_key)),
            reply_markup=categories_keyboard(user_id),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            WELCOME_ROOMS,
            reply_markup=rooms_keyboard(),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data == CALLBACK_STOP_BOT)
async def callback_stop_bot(callback: CallbackQuery) -> None:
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
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    if await get_user_room_info(user.id) is None:
        await callback.message.edit_text(
            "Сначала выбери комнату:",
            reply_markup=rooms_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()
        return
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


@router.callback_query(F.data.startswith(PREFIX_FORMAT))
async def callback_format(callback: CallbackQuery) -> None:
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    room_info = await get_user_room_info(user.id)
    if room_info is None:
        await callback.message.edit_text(
            "Сначала выбери комнату:",
            reply_markup=rooms_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()
        return
    room_id, role_key = room_info

    rest = callback.data.removeprefix(PREFIX_FORMAT)
    if ":" not in rest:
        await callback.answer("Ошибка формата")
        return
    fmt, category = rest.split(":", 1)
    is_debate = fmt == "debate"
    format_name = "Дебаты (за/против)" if is_debate else "Обсуждение"

    last_topic = await get_user_last_topic(user.id)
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
    personal = role_title(role_key)

    card = format_card(
        topic_text,
        format_name,
        questions,
        roles,
        rules,
        TIMING_PREP,
        TIMING_SPEECH,
        TIMING_QUESTIONS,
        room_id=room_id,
        personal_role_title=personal,
    )
    text_with_rate = f"{card}\n\n{RATE_QUESTION}"
    is_leading = role_key == "leading"
    await callback.message.edit_text(
        text_with_rate,
        reply_markup=rate_keyboard(
            topic_id,
            room_id=room_id,
            show_timer_for_leading=is_leading,
        ),
        parse_mode="HTML",
    )
    await set_user_last_topic(user.id, topic_id)
    await callback.answer()
    logger.info("User %s: topic %s room %s", user.id, topic_id, room_id)


@router.callback_query(F.data.startswith("like:"))
async def callback_like(callback: CallbackQuery) -> None:
    topic_id = callback.data.removeprefix("like:")
    await record_vote(topic_id, is_like=True)
    await callback.message.edit_text(THANKS_VOTE, reply_markup=back_only_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("dislike:"))
async def callback_dislike(callback: CallbackQuery) -> None:
    topic_id = callback.data.removeprefix("dislike:")
    await record_vote(topic_id, is_like=False)
    await callback.message.edit_text(THANKS_VOTE, reply_markup=back_only_keyboard())
    await callback.answer()
