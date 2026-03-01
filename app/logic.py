# app/logic.py: загрузка тем, выбор по весам, вопросы и роли
import json
import random
from pathlib import Path
from typing import Any

from config import TOPICS_PATH
from app.texts import ROLES_DISCUSSION, ROLES_DEBATE, RULES_DISCUSSION, RULES_DEBATE

# Типы: категория -> список тем {id, text}
TopicsDict = dict[str, list[dict[str, str]]]

_TOPICS_CACHE: TopicsDict | None = None


def load_topics() -> TopicsDict:
    """Загружает topics.json. Кэширует результат. При ошибке — исключение."""
    global _TOPICS_CACHE
    if _TOPICS_CACHE is not None:
        return _TOPICS_CACHE
    if not TOPICS_PATH.exists():
        raise FileNotFoundError(f"Файл не найден: {TOPICS_PATH}")
    with open(TOPICS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("topics.json должен быть объектом с категориями")
    _TOPICS_CACHE = data
    return _TOPICS_CACHE


def get_categories() -> list[str]:
    """Список названий категорий."""
    return list(load_topics().keys())


def get_questions_for_topic(topic_text: str, is_debate: bool) -> list[str]:
    """Генерирует 3 вопроса для старта по шаблону (без ИИ)."""
    if is_debate:
        return [
            f"Почему тема «{topic_text}» важна?",
            "Какие аргументы «за» можно привести?",
            "Какие аргументы «против» можно привести?",
        ]
    return [
        f"Что ты думаешь о теме «{topic_text}»?",
        "Приведи пример из жизни или из книг.",
        "С чем бы ты согласился или не согласился и почему?",
    ]


def get_roles_and_rules(is_debate: bool) -> tuple[dict[str, str], str]:
    """Роли и правила в зависимости от формата."""
    if is_debate:
        return ROLES_DEBATE, RULES_DEBATE
    return ROLES_DISCUSSION, RULES_DISCUSSION


def topic_weight(up: int, down: int) -> int:
    """Вес темы: max(1, 1 + up - down)."""
    return max(1, 1 + up - down)


def get_topic_info(topic_id: str) -> tuple[str, str] | None:
    """Возвращает (текст темы, категория) по topic_id или None."""
    for cat, topics in load_topics().items():
        for t in topics:
            if t["id"] == topic_id:
                return t["text"], cat
    return None


def choose_topic_weighted(
    category: str,
    topic_stats: dict[str, tuple[int, int]],
    exclude_topic_id: str | None,
) -> dict[str, str] | None:
    """
    Выбирает тему в категории взвешенным случайным выбором.
    Исключает exclude_topic_id (последняя выданная пользователю).
    """
    topics = load_topics().get(category)
    if not topics:
        return None
    # Исключаем последнюю тему
    candidates = [t for t in topics if t["id"] != exclude_topic_id]
    if not candidates:
        candidates = topics  # fallback: все темы
    weights = []
    for t in candidates:
        tid = t["id"]
        up, down = topic_stats.get(tid, (0, 0))
        weights.append(topic_weight(up, down))
    chosen = random.choices(candidates, weights=weights, k=1)[0]
    return chosen
