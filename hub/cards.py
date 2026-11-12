"""Хранение черновиков карточек (SQLite).

Одна таблица: карточка целиком лежит в JSON-поле, потому что набор
характеристик зависит от категории и меняется. Всё, по чему мы ищем —
арендатор, статус, артикул — вынесено в отдельные столбцы.

Каждый запрос ограничен арендатором (tenant): продавец не должен видеть
чужие карточки ни при каком раскладе.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from typing import Any

ALMATY = timezone(timedelta(hours=5))

DRAFT = "draft"
PUBLISHING = "publishing"
PUBLISHED = "published"
ERROR = "error"
STATUSES = (DRAFT, PUBLISHING, PUBLISHED, ERROR)

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id          TEXT PRIMARY KEY,
    tenant      TEXT NOT NULL,
    status      TEXT NOT NULL,
    article     INTEGER,
    source_url  TEXT,
    name        TEXT,
    payload     TEXT NOT NULL,
    error       TEXT,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS cards_tenant_idx ON cards (tenant, updated_at DESC);
"""


class CardError(Exception):
    """Ошибка работы с карточкой, текст можно показать продавцу."""


def now() -> str:
    return datetime.now(ALMATY).isoformat(timespec="seconds")


def connect(path: str = "kaspi_hub.db") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    return conn


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "status": row["status"],
        "article": row["article"],
        "source_url": row["source_url"],
        "name": row["name"],
        "error": row["error"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "card": json.loads(row["payload"]),
    }


def create(conn: sqlite3.Connection, tenant: str, card: dict) -> dict[str, Any]:
    """Сохранить распарсенную карточку как черновик."""
    if not tenant:
        raise CardError("Не определён магазин.")
    card_id = uuid.uuid4().hex
    stamp = now()
    with conn:
        conn.execute(
            "INSERT INTO cards (id, tenant, status, article, source_url, name, payload,"
            " error, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)",
            (card_id, tenant, DRAFT, card.get("article"), card.get("source_url"),
             card.get("name"), json.dumps(card, ensure_ascii=False), stamp, stamp),
        )
    return get(conn, tenant, card_id)


def get(conn: sqlite3.Connection, tenant: str, card_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM cards WHERE id = ? AND tenant = ?", (card_id, tenant)
    ).fetchone()
    if row is None:
        raise CardError("Карточка не найдена.")
    return _row_to_dict(row)


def iter_cards(conn: sqlite3.Connection, tenant: str,
               status: str | None = None, limit: int = 200) -> Iterator[dict[str, Any]]:
    """Карточки арендатора, свежие сверху. Генератор — таблица может расти."""
    sql = "SELECT * FROM cards WHERE tenant = ?"
    params: list[Any] = [tenant]
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY updated_at DESC LIMIT ?"
    params.append(int(limit))
    for row in conn.execute(sql, params):
        yield _row_to_dict(row)


def update(conn: sqlite3.Connection, tenant: str, card_id: str, card: dict) -> dict[str, Any]:
    """Переписать содержимое черновика (правки продавца или подсказки ИИ)."""
    current = get(conn, tenant, card_id)
    if current["status"] == PUBLISHED:
        raise CardError("Опубликованную карточку изменить нельзя.")
    with conn:
        conn.execute(
            "UPDATE cards SET payload = ?, name = ?, updated_at = ? WHERE id = ? AND tenant = ?",
            (json.dumps(card, ensure_ascii=False), card.get("name"), now(), card_id, tenant),
        )
    return get(conn, tenant, card_id)


def set_status(conn: sqlite3.Connection, tenant: str, card_id: str,
               status: str, error: str | None = None) -> dict[str, Any]:
    if status not in STATUSES:
        raise CardError("Неизвестный статус карточки.")
    get(conn, tenant, card_id)
    with conn:
        conn.execute(
            "UPDATE cards SET status = ?, error = ?, updated_at = ? WHERE id = ? AND tenant = ?",
            (status, error, now(), card_id, tenant),
        )
    return get(conn, tenant, card_id)


def delete(conn: sqlite3.Connection, tenant: str, card_id: str) -> None:
    get(conn, tenant, card_id)
    with conn:
        conn.execute("DELETE FROM cards WHERE id = ? AND tenant = ?", (card_id, tenant))


def counts(conn: sqlite3.Connection, tenant: str) -> dict[str, int]:
    rows = conn.execute(
        "SELECT status, COUNT(*) AS n FROM cards WHERE tenant = ? GROUP BY status", (tenant,)
    ).fetchall()
    result = {status: 0 for status in STATUSES}
    for row in rows:
        result[row["status"]] = row["n"]
    return result
