# app/texts.py: все тексты и шаблоны сообщений бота (русский)

# Приветствие и помощь
WELCOME = (
    "👋 Привет! Я бот для проведения классных дискуссий.\n\n"
    "Выбери категорию темы — я подберу тему, вопросы для старта, роли и правила."
)
WELCOME_ROOMS = (
    "👋 Привет! Сначала выбери <b>комнату</b> — так класс сам разделится на группы без ручного деления.\n\n"
    "Все, кто выберет одну и ту же комнату, играют вместе. Бот назначит каждому роль "
    "(ведущий, команда «За», «Против», секретарь) по порядку входа.\n\n"
    "Затем ты сможешь выбрать тему дискуссии."
)


def main_after_room(room_id: int, role_title: str) -> str:
    """Экран после выбора комнаты."""
    return (
        f"✅ Ты в <b>комнате {room_id}</b>.\n"
        f"<b>Твоя роль:</b> {role_title}\n\n"
        "Роли назначаются по порядку входа: 1-й — ведущий, 2-й — «За», 3-й — «Против», 4-й — секретарь, далее — доп. участник.\n\n"
        "Теперь выбери категорию темы:"
    )

HELP = (
    "📖 <b>Как пользоваться</b>\n\n"
    "1) <b>Комната</b> — выбери номер комнаты (одна группа = одна комната).\n"
    "2) <b>Тема</b> — категория → формат → бот выдаёт карточку и твою роль в комнате.\n"
    "3) <b>Ведущий</b> запускает таймер на 1, 2 или 3 минуты; затем можно <b>остановить время</b> или <b>закончить монолог</b> досрочно.\n\n"
    "• <b>/start</b> — начать (или сменить комнату)\n"
    "• <b>/new</b> — выбрать комнату и тему заново\n"
    "• <b>/stats</b> — статистика по темам\n\n"
    "После темы можно поставить 👍 или 👎."
)
NO_TOPICS_IN_CATEGORY = "В этой категории пока нет тем."
THANKS_VOTE = "Спасибо! Я запомнил. 👍"
ERROR_TOPICS_FILE = "Ошибка: не найден или повреждён файл topics.json. Проверьте проект."
ERROR_NO_TOKEN = "Не задан BOT_TOKEN. Создайте .env из .env.example и укажите токен."

# Роли по форматам
ROLES_DISCUSSION = {
    "leading": "Ведущий: задаёт вопросы и следит за временем",
    "team_a": "Команда «За»: аргументы в поддержку",
    "team_b": "Команда «Против»: аргументы против",
    "secretary": "Секретарь: записывает главные мысли",
}
ROLES_DEBATE = {
    "leading": "Ведущий: объявляет тему и следит за регламентом",
    "team_a": "Команда «За»: защищает свою позицию",
    "team_b": "Команда «Против»: приводит контраргументы",
    "secretary": "Секретарь: фиксирует аргументы обеих сторон",
}

# Правила
RULES_DISCUSSION = (
    "• Говорим по очереди, не перебиваем\n"
    "• Уважаем мнение других\n"
    "• Подкрепляем мысли примерами"
)
RULES_DEBATE = (
    "• Чётко соблюдаем время выступлений\n"
    "• Аргументы должны быть по теме\n"
    "• Вопросы задаём после выступления"
)

# Шаблон карточки дискуссии
def format_card(
    topic_text: str,
    format_name: str,
    questions: list[str],
    roles: dict[str, str],
    rules: str,
    prep_min: int,
    speech_min: int,
    questions_min: int,
    room_id: int | None = None,
    personal_role_title: str | None = None,
) -> str:
    lines: list[str] = []
    if room_id is not None and personal_role_title:
        lines.append(f"<b>Комната {room_id}</b> · <b>Твоя роль:</b> {personal_role_title}")
        lines.append("")
    lines.extend(
        [
            f"<b>Тема:</b> {topic_text}",
            f"<b>Формат:</b> {format_name}",
            "",
            "<b>Вопросы для старта:</b>",
        ]
    )
    for i, q in enumerate(questions, 1):
        lines.append(f"{i}) {q}")
    lines.append("")
    lines.append("<b>Роли (общие для группы):</b>")
    for role_text in roles.values():
        lines.append(f"• {role_text}")
    lines.append("")
    lines.append("<b>Правила:</b>")
    for rule in rules.strip().split("\n"):
        lines.append(f"• {rule.strip('• ')}")
    lines.append("")
    lines.append(
        f"<b>Тайминг:</b> {prep_min} мин подготовка → {speech_min} мин выступления → {questions_min} мин вопросы"
    )
    return "\n".join(lines)


# Таймер (ведущий)
TIMER_STARTED = "⏱ <b>Ведущий запустил таймер монолога: {minutes} мин.</b>\nНачали!"
TIMER_ENDED = "⏱ <b>Время вышло!</b> ({minutes} мин. монолога)"
TIMER_STOPPED = "⏱ <b>Ведущий остановил таймер.</b> Монолог не засчитан по времени."
TIMER_NO_RIGHTS = "Только ведущий может запускать таймер."
TIMER_CONTROL_HINT = (
    "⏱ <b>Таймер {minutes} мин идёт.</b>\n"
    "• <b>Остановить время</b> — прервать отсчёт (без сигнала «время вышло»).\n"
    "• <b>Закончить время монолога</b> — сразу дать сигнал всем, что время вышло."
)
TIMER_CONTROL_DONE = "⏱ Управление таймером завершено."

# Оценка темы
RATE_QUESTION = "Оцените тему:"
LIKE_CALLBACK = "like"
DISLIKE_CALLBACK = "dislike"


# Статистика
def format_stats(
    top_topics: list[tuple[str, str, int]],
    top_categories: list[tuple[str, int]],
    total_votes: int,
) -> str:
    lines = [
        "📊 <b>Статистика</b>",
        "",
        "<b>Топ-3 темы по лайкам:</b>",
    ]
    for topic_text, category, up in top_topics:
        lines.append(f"• {topic_text} ({category}) — 👍 {up}")
    lines.append("")
    lines.append("<b>Топ-3 категории по лайкам:</b>")
    for cat, total in top_categories:
        lines.append(f"• {cat} — 👍 {total}")
    lines.append("")
    lines.append(f"Всего оценок: {total_votes}")
    return "\n".join(lines)
