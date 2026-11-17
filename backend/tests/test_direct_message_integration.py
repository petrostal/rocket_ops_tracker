from __future__ import annotations

from copy import deepcopy

import pytest
from pydantic import ValidationError

from app.config import get_settings
from app.models.task import Task
from app.integrations.rocketchat.validation import integration_validation_message
from app.schemas.integration import MessageSource
from tests.test_auth_and_integration import integration_headers


def message_payload():
    return {
        "user": {"rocket_chat_user_id": "rc-direct-user", "username": "direct-user", "display_name": "Direct User"},
        "source": {"room_id": "direct-room-id", "room_type": "d", "message_id": "direct-message-id",
                   "author_id": "rc-author", "author_username": "author", "timestamp": "2026-11-17T06:00:00Z",
                   "text": "Work discussed in a direct conversation"},
        "title": "Task from direct conversation",
    }


@pytest.mark.parametrize("name", [None, "", "   ", "\t\n"])
def test_installed_app_can_create_task_from_unnamed_direct_room(client, db, name):
    payload = message_payload()
    if name is not None:
        payload["source"]["room_name"] = name
    original = deepcopy(payload)
    response = client.post("/api/integrations/rocketchat/task-from-message", json=payload,
                           headers=integration_headers("unnamed-direct-message-0001"))
    assert response.status_code == 201
    task = db.get(Task, response.json()["id"])
    assert task.rocket_chat_room_id == "direct-room-id"
    assert task.rocket_chat_room_name == "direct-room-id"
    assert task.rocket_chat_room_type == "d"
    assert task.rocket_chat_message_snippet == original["source"]["text"]
    assert task.rocket_chat_message_url == f"{get_settings().rocketchat_url}/direct/author?msg=direct-message-id"
    assert task.creator.username == "direct-user"
    duplicate = client.post("/api/integrations/rocketchat/task-from-message", json=payload,
                            headers=integration_headers("unnamed-direct-message-0002"))
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["existing_task_id"] == task.id
    assert payload == original


def test_explicit_null_direct_room_name_and_named_rooms():
    source = message_payload()["source"]
    assert MessageSource.model_validate({**source, "room_name": None}).room_name == source["room_id"]
    assert MessageSource.model_validate({**source, "room_name": "Named conversation"}).room_name == "Named conversation"
    for room_type in ["c", "p"]:
        assert MessageSource.model_validate({**source, "room_type": room_type, "room_name": "operations"}).room_name == "operations"


def test_direct_room_normalization_does_not_modify_the_callers_input():
    source = message_payload()["source"]
    original = deepcopy(source)
    assert MessageSource.model_validate(source).room_name == source["room_id"]
    assert source == original


def test_validation_message_does_not_echo_unknown_fields_input_or_internal_errors():
    message = integration_validation_message([{
        "loc": ("body", "submitted-sensitive-field"), "type": "value_error",
        "input": "submitted-sensitive-value", "msg": "internal-sensitive-error",
        "ctx": {"error": ValueError("internal-sensitive-error")},
    }] * 8)
    assert message == "Проверьте данные задачи: Данные задачи — некорректное значение."


@pytest.mark.parametrize("room_type", ["c", "p"])
def test_channel_names_are_still_required_and_error_is_readable(client, db, room_type):
    payload = message_payload()
    payload["source"]["room_type"] = room_type
    response = client.post("/api/integrations/rocketchat/task-from-message", json=payload,
                           headers=integration_headers("missing-channel-name-0001"))
    assert response.status_code == 422
    assert response.json()["detail"] == "Проверьте данные задачи: Название комнаты — поле не заполнено."
    assert db.query(Task).count() == 0


@pytest.mark.parametrize("room_id", [None, "", "x" * 65])
def test_direct_room_identifier_is_not_relaxed(room_id):
    source = message_payload()["source"]
    source["room_id"] = room_id
    with pytest.raises(ValidationError):
        MessageSource.model_validate(source)


@pytest.mark.parametrize("name", [42, ["room"], {"room": "value"}])
def test_invalid_direct_room_name_type_is_not_silently_replaced(name):
    source = {**message_payload()["source"], "room_name": name}
    with pytest.raises(ValidationError):
        MessageSource.model_validate(source)


@pytest.mark.parametrize(("field", "value", "expected"), [
    ("title", "x" * 501, "Название — не более 500 символов"),
    ("due_date", "17.11.2026T23:59:00Z", "Срок — укажите дату в формате ГГГГ-ММ-ДД"),
    ("priority", "not-a-priority", "Приоритет — выберите значение из списка"),
])
def test_integration_validation_errors_display_in_installed_app(client, db, field, value, expected):
    payload = message_payload()
    payload[field] = value
    response = client.post("/api/integrations/rocketchat/task-from-message", json=payload,
                           headers=integration_headers("readable-validation-error-0001"))
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert isinstance(detail, str)
    assert expected in detail
    assert value not in detail
    assert payload["source"]["text"] not in detail
    assert db.query(Task).count() == 0


def test_web_validation_errors_keep_their_existing_format(auth_client):
    response = auth_client.post("/api/tasks", json={"title": ""})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_unnamed_direct_message_still_requires_integration_auth(client, db):
    assert client.post("/api/integrations/rocketchat/task-from-message", json=message_payload()).status_code == 401
    assert db.query(Task).count() == 0
