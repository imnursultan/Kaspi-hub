"""ИИ-помощник для доработки карточки перед публикацией в Kaspi.

Умеет: переписать название, переписать/перевести описание, предложить
категорию Kaspi и заполнить её обязательные характеристики.

Работает через официальный SDK Anthropic. Ключ берётся из переменной
окружения ``ANTHROPIC_API_KEY`` и никогда не логируется и не отдаётся
наружу. Если ключа нет — модуль просто сообщает, что помощник выключен,
и остальная часть сервиса продолжает работать.
"""

from __future__ import annotations

import logging
import os
from typing import Any

log = logging.getLogger(__name__)

MODEL = os.environ.get("KASPI_AI_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("KASPI_AI_EFFORT", "medium")
MAX_TOKENS = 16000
TIMEOUT = 90.0

FIELDS = ("name", "description", "category", "attributes")

SYSTEM = (
    "Ты помогаешь продавцу Kaspi.kz перенести карточку товара с Wildberries "
    "в казахстанский маркетплейс Kaspi.\n"
    "Правила:\n"
    "1. Пиши по-русски, если не попросили другой язык.\n"
    "2. Название — до 120 символов: тип товара, бренд, модель, ключевая "
    "характеристика. Без КАПСА, эмодзи, слов «хит», «топ», «скидка».\n"
    "3. Описание — 3–6 коротких абзацев или пунктов, по фактам из исходной "
    "карточки. Не выдумывай характеристики, которых нет в данных.\n"
    "4. Убирай всё, что относится к Wildberries: упоминания WB, их доставки, "
    "акций, отзывов и баллов.\n"
    "5. Для характеристик бери значения только из данных товара. Если значения "
    "нет — оставь пустую строку, не угадывай.\n"
    "6. Категорию выбирай строго из предложенного списка кодов."
)


class AiError(Exception):
    """Ошибка помощника, которую можно показать продавцу."""


def available() -> bool:
    """Настроен ли ключ. Значение ключа наружу не отдаём."""
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _schema(fields: tuple[str, ...], category_codes: list[str]) -> dict[str, Any]:
    properties: dict[str, Any] = {}
    if "name" in fields:
        properties["name"] = {"type": "string", "maxLength": 120}
    if "description" in fields:
        properties["description"] = {"type": "string"}
    if "category" in fields:
        properties["category_code"] = {
            "type": "string",
            "enum": category_codes or [""],
        }
    if "attributes" in fields:
        properties["attributes"] = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "value": {"type": "string"},
                },
                "required": ["name", "value"],
                "additionalProperties": False,
            },
        }
    properties["notes"] = {
        "type": "string",
        "description": "Одна фраза: что стоит проверить продавцу вручную.",
    }
    return {
        "type": "object",
        "properties": properties,
        "required": sorted(properties),
        "additionalProperties": False,
    }


def _prompt(card: dict, fields: tuple[str, ...], lang: str,
            category_options: list[dict]) -> str:
    lines = [
        "Исходная карточка с Wildberries.",
        f"Название: {card.get('name') or '—'}",
        f"Бренд: {card.get('brand') or '—'}",
        f"Категория на WB: {card.get('wb_category') or '—'}",
        f"Описание: {card.get('description') or '—'}",
        "Характеристики:",
    ]
    characteristics = card.get("characteristics") or []
    if characteristics:
        lines.extend(f"  - {c.get('name')}: {c.get('value')}" for c in characteristics)
    else:
        lines.append("  (нет)")

    if "category" in fields or "attributes" in fields:
        lines.append("\nДоступные категории Kaspi (код — название — обязательные характеристики):")
        for option in category_options:
            attrs = ", ".join(option.get("attributes") or []) or "—"
            lines.append(f"  - {option['code']} — {option['title']} — {attrs}")

    wanted = {
        "name": "название",
        "description": "описание",
        "category": "код категории Kaspi",
        "attributes": "обязательные характеристики выбранной категории",
    }
    lines.append("\nНужно подготовить: " + ", ".join(wanted[f] for f in fields) + ".")
    lines.append(f"Язык результата: {lang}.")
    return "\n".join(lines)


def enhance(card: dict, fields: tuple[str, ...] = FIELDS, lang: str = "русский",
            category_options: list[dict] | None = None,
            client: Any | None = None) -> dict[str, Any]:
    """Предложить улучшенные поля карточки.

    Возвращает словарь только с запрошенными полями плюс ``notes``.
    Ничего не сохраняет: решение применить правку принимает продавец.
    """
    if not fields:
        raise AiError("Не выбрано ни одного поля для доработки.")
    unknown = [f for f in fields if f not in FIELDS]
    if unknown:
        raise AiError(f"Неизвестное поле для доработки: {', '.join(unknown)}.")

    if client is None:
        if not available():
            raise AiError("ИИ-помощник не настроен. Обратитесь к администратору.")
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - зависимость объявлена
            raise AiError("ИИ-помощник не установлен на сервере.") from exc
        client = anthropic.Anthropic(timeout=TIMEOUT)

    options = category_options or []
    codes = [option["code"] for option in options]

    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM,
            messages=[{"role": "user", "content": _prompt(card, fields, lang, options)}],
            output_config={
                "effort": EFFORT,
                "format": {"type": "json_schema", "schema": _schema(fields, codes)},
            },
        )
    except Exception as exc:  # SDK поднимает свои типы; наружу отдаём одно сообщение
        log.warning("AI request failed: %s", type(exc).__name__)
        raise AiError("ИИ-помощник сейчас недоступен. Попробуйте позже.") from exc

    if getattr(response, "stop_reason", None) == "refusal":
        raise AiError("ИИ-помощник отказался обрабатывать этот товар.")

    return _parse(response)


def _parse(response: Any) -> dict[str, Any]:
    import json

    text = next(
        (block.text for block in getattr(response, "content", [])
         if getattr(block, "type", None) == "text"),
        "",
    )
    if not text:
        raise AiError("ИИ-помощник вернул пустой ответ.")
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise AiError("ИИ-помощник вернул ответ в неожиданном виде.") from exc
    if not isinstance(data, dict):
        raise AiError("ИИ-помощник вернул ответ в неожиданном виде.")
    return data
