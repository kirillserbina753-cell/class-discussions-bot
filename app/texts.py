# app/texts.py: все тексты и шаблоны сообщений бота (русский)

# Приветствие и помощь
WELCOME = (
    "👋 Привет! Я бот для проведения классных дискуссий.\n\n"
    "Выбери категорию темы — я подберу тему, вопросы для старта, роли и правила."
)
HELP = (
    "📖 <b>Как пользоваться</b>\n\n"
    "• <b>/start</b> — начать выбор темы (категория → формат → карточка дискуссии)\n"
    "• <b>/new</b> — выбрать тему заново\n"
    "• <b>/stats</b> — посмотреть статистику: топ тем и категорий по лайкам\n\n"
    "После каждой темы можно поставить 👍 или 👎 — бот будет чаще предлагать понравившиеся темы."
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
) -> str:
    lines = [
        f"<b>Тема:</b> {topic_text}",
        f"<b>Формат:</b> {format_name}",
        "",
        "<b>Вопросы для старта:</b>",
    ]
    for i, q in enumerate(questions, 1):
        lines.append(f"{i}) {q}")
    lines.append("")
    lines.append("<b>Роли:</b>")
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
