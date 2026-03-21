# app/rooms.py: роли в комнате и подписи
from typing import Final

# Порядок выдачи ролей при входе в комнату (1-й — ведущий, 2-й — за, …)
ROLE_ORDER: Final[list[str]] = ["leading", "team_a", "team_b", "secretary"]
ROLE_EXTRA: Final[str] = "extra"  # 5-й и далее

ROLE_LABELS: Final[dict[str, str]] = {
    "leading": "Ведущий",
    "team_a": "Команда «За»",
    "team_b": "Команда «Против»",
    "secretary": "Секретарь",
    "extra": "Дополнительный участник",
}


def role_title(role_key: str) -> str:
    """Человекочитаемое название роли."""
    return ROLE_LABELS.get(role_key, role_key)
