"""Маршруты API для копирования карточек. Без фреймворков.

Чистые функции: на вход метод, путь, тело и соединение с базой, на выход
код ответа и словарь. Благодаря этому маршруты тестируются без сокетов и
легко переносятся в любой существующий сервер.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections.abc import Callable
from typing import Any

from hub import ai, cards, categories, wb

log = logging.getLogger(__name__)

_CARD_PATH = re.compile(r"^/api/cards/([0-9a-f]{32})(/ai|/publish)?$")

# Чем длиннее описание, тем дороже ИИ и тем медленнее страница.
MAX_DESCRIPTION = 20_000
MAX_NAME = 300
MAX_PRICE_KZT = 100_000_000  # 100 млн ₸ — заведомо выше любой реальной цены
MAX_IMAGES = 30

# Не чаще одного разбора ссылки в N секунд на магазин: за каждым разбором
# стоят два запроса к Wildberries.
IMPORT_COOLDOWN_SECONDS = 3.0
_last_import: dict[str, float] = {}
_import_lock = threading.Lock()


class ApiError(Exception):
    """Ошибка с кодом ответа и текстом для продавца."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _require(body: Any, field: str) -> Any:
    if not isinstance(body, dict) or field not in body:
        raise ApiError(400, f"Не передано поле «{field}».")
    return body[field]


def _clean_card(card: Any) -> dict:
    """Проверить карточку, пришедшую от продавца, перед сохранением."""
    if not isinstance(card, dict):
        raise ApiError(400, "Карточка передана в неверном формате.")
    name = str(card.get("name") or "").strip()
    if not name:
        raise ApiError(400, "У карточки должно быть название.")
    if len(name) > MAX_NAME:
        raise ApiError(400, f"Название длиннее {MAX_NAME} символов.")
    if len(str(card.get("description") or "")) > MAX_DESCRIPTION:
        raise ApiError(400, "Описание слишком длинное.")
    images = card.get("images") or []
    if not isinstance(images, list):
        raise ApiError(400, "Список фотографий передан в неверном формате.")

    cleaned = dict(card)
    cleaned["name"] = name
    # Только https: иначе в src картинки могла бы попасть ссылка javascript:.
    cleaned["images"] = [
        str(url) for url in images if str(url).startswith("https://")
    ][:MAX_IMAGES]
    cleaned["price_kzt"] = _clean_price(card.get("price_kzt"))
    return cleaned


def _clean_price(value: Any) -> int | None:
    """Цена в тенге: целое, не отрицательное, в разумных пределах."""
    if value in (None, ""):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ApiError(400, "Цена указана в неверном формате.")
    try:
        price = int(float(value))
    except (TypeError, ValueError) as exc:
        raise ApiError(400, "Цена должна быть числом.") from exc
    if price < 0:
        raise ApiError(400, "Цена не может быть отрицательной.")
    if price > MAX_PRICE_KZT:
        raise ApiError(400, "Цена выглядит неправдоподобно большой.")
    return price


def _check_import_rate(tenant: str) -> None:
    now = time.monotonic()
    with _import_lock:
        previous = _last_import.get(tenant, 0.0)
        if now - previous < IMPORT_COOLDOWN_SECONDS:
            raise ApiError(429, "Слишком часто. Подождите пару секунд и повторите.")
        _last_import[tenant] = now


def _publishable(card: dict) -> list[str]:
    """Чего не хватает карточке для отправки на модерацию Kaspi."""
    missing: list[str] = []
    if not str(card.get("name") or "").strip():
        missing.append("название")
    if not card.get("images"):
        missing.append("хотя бы одно фото")
    if not str(card.get("kaspi_category") or "").strip():
        missing.append("категория Kaspi")
    if not card.get("price_kzt"):
        missing.append("цена в тенге")
    return missing


def handle(method: str, path: str, body: Any, tenant: str, conn: Any,
           publisher: Callable[[dict], dict] | None = None) -> tuple[int, dict]:
    """Разобрать запрос и выполнить его. Исключения ловит вызывающий сервер."""
    if not tenant:
        raise ApiError(401, "Магазин не определён. Войдите заново.")

    if path == "/api/categories" and method == "GET":
        return 200, {"categories": categories.options()}

    if path == "/api/ai/status" and method == "GET":
        return 200, {"available": ai.available()}

    if path == "/api/cards" and method == "GET":
        return 200, {
            "cards": list(cards.iter_cards(conn, tenant)),
            "counts": cards.counts(conn, tenant),
        }

    if path == "/api/cards/import" and method == "POST":
        return _import(body, tenant, conn)

    match = _CARD_PATH.match(path)
    if match:
        card_id, suffix = match.group(1), match.group(2)
        if suffix is None and method == "GET":
            return 200, {"card": cards.get(conn, tenant, card_id)}
        if suffix is None and method == "PUT":
            card = _clean_card(_require(body, "card"))
            return 200, {"card": cards.update(conn, tenant, card_id, card)}
        if suffix is None and method == "DELETE":
            cards.delete(conn, tenant, card_id)
            return 200, {"deleted": card_id}
        if suffix == "/ai" and method == "POST":
            return _ai(body, tenant, conn, card_id)
        if suffix == "/publish" and method == "POST":
            return _publish(tenant, conn, card_id, publisher)

    raise ApiError(404, "Неизвестный запрос.")


def _import(body: Any, tenant: str, conn: Any) -> tuple[int, dict]:
    """Ссылка на товар Wildberries -> сохранённый черновик карточки Kaspi."""
    link = _require(body, "link")
    _check_import_rate(tenant)
    try:
        parsed = wb.fetch_card(str(link))
    except wb.WbError as exc:
        raise ApiError(400, str(exc)) from exc

    guess = categories.suggest(parsed.get("wb_category", ""), parsed.get("name", ""))
    parsed["kaspi_category"] = guess["code"]
    parsed["kaspi_category_title"] = guess["title"]
    parsed["kaspi_category_confidence"] = guess["confidence"]
    parsed["required_attributes"] = guess["attributes"]
    _prefill_brand(parsed)
    # Цену в тенге продавец ставит сам: курс и наценка — его решение,
    # а не наша догадка из рублёвой цены WB.
    parsed["price_kzt"] = None
    return 201, {"card": cards.create(conn, tenant, parsed)}


def _prefill_brand(card: dict) -> None:
    """Kaspi требует «Бренд» почти везде, а на WB он лежит отдельным полем."""
    brand = str(card.get("brand") or "").strip()
    chars = card.get("characteristics") or []
    if not brand or any(c.get("name") == "Бренд" for c in chars):
        return
    card["characteristics"] = [{"name": "Бренд", "value": brand}, *chars]


def _ai(body: Any, tenant: str, conn: Any, card_id: str) -> tuple[int, dict]:
    """Подсказки ИИ. Ничего не сохраняем — применяет продавец."""
    row = cards.get(conn, tenant, card_id)
    requested = (body or {}).get("fields") or list(ai.FIELDS)
    if not isinstance(requested, list):
        raise ApiError(400, "Поле «fields» должно быть списком.")
    lang = str((body or {}).get("lang") or "русский")
    try:
        suggestion = ai.enhance(
            row["card"], tuple(requested), lang, categories.options()
        )
    except ai.AiError as exc:
        raise ApiError(503, str(exc)) from exc
    return 200, {"suggestion": suggestion}


def _publish(tenant: str, conn: Any, card_id: str,
             publisher: Callable[[dict], dict] | None) -> tuple[int, dict]:
    """Отправить карточку в Kaspi.

    Сама отправка — отдельная интеграция с кабинетом Kaspi. Пока она не
    подключена, честно говорим об этом и не выдаём черновик за
    опубликованный товар.
    """
    row = cards.get(conn, tenant, card_id)
    missing = _publishable(row["card"])
    if missing:
        raise ApiError(400, "Заполните перед публикацией: " + ", ".join(missing) + ".")

    if publisher is None:
        raise ApiError(501, "Отправка в Kaspi ещё не подключена на этом сервере.")

    cards.set_status(conn, tenant, card_id, cards.PUBLISHING)
    try:
        result = publisher(row["card"])
    except Exception as exc:  # интеграция чужая — не роняем поток
        log.warning("Публикация карточки %s не удалась: %s", card_id, type(exc).__name__)
        cards.set_status(conn, tenant, card_id, cards.ERROR,
                         "Kaspi не принял карточку. Попробуйте позже.")
        raise ApiError(502, "Kaspi не принял карточку. Попробуйте позже.") from exc

    return 200, {"card": cards.get(conn, tenant, card_id), "result": result}
