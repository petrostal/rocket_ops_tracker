from __future__ import annotations

from collections.abc import Sequence
from typing import Any


FIELD_LABELS = {
    "title": "Название", "description": "Описание", "priority": "Приоритет",
    "due_date": "Срок", "assignee": "Исполнитель", "assignee_username": "Исполнитель",
    "user": "Пользователь", "source": "Исходное сообщение",
    "source.room_id": "Идентификатор комнаты", "source.room_name": "Название комнаты",
    "source.room_type": "Тип комнаты", "source.message_id": "Идентификатор сообщения",
    "source.text": "Текст исходного сообщения", "source.timestamp": "Дата исходного сообщения",
}


def integration_validation_message(errors: Sequence[dict[str, Any]]) -> str:
    """Give installed apps a useful string, never echo submitted data or headers."""
    messages: list[str] = []
    for error in errors[:5]:
        parts = [str(part) for part in error.get("loc", ()) if part != "body"]
        field = FIELD_LABELS.get(".".join(parts), FIELD_LABELS.get(parts[0] if parts else "", "Данные задачи"))
        kind = str(error.get("type", ""))
        context = error.get("ctx") or {}
        if kind == "missing":
            reason = "поле не заполнено"
        elif kind == "string_too_long" and isinstance(context.get("max_length"), int):
            reason = f"не более {context['max_length']} символов"
        elif kind == "string_too_short" and isinstance(context.get("min_length"), int):
            reason = f"не менее {context['min_length']} символов"
        elif kind.startswith("datetime") and parts == ["due_date"]:
            reason = "укажите дату в формате ГГГГ-ММ-ДД"
        elif kind == "enum":
            reason = "выберите значение из списка"
        else:
            reason = "некорректное значение"
        message = f"{field} — {reason}"
        if message not in messages:
            messages.append(message)
    return "Проверьте данные задачи: " + "; ".join(messages or ["некорректный запрос"]) + "."
