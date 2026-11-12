"""Подбор категории Kaspi по категории Wildberries.

Таблица здесь — стартовая и заведомо неполная: у Kaspi свой справочник
категорий, он меняется. Поэтому:

* совпадение по ключевым словам даёт только ПОДСКАЗКУ (`confidence`);
* продавец всегда может выбрать категорию руками;
* таблицу можно заменить своим файлом через :func:`load_catalog`.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

log = logging.getLogger(__name__)

# code -> {title, keywords, attributes}
# attributes: обязательные характеристики Kaspi для этой категории.
_BUILTIN: dict[str, dict[str, Any]] = {
    "Phones:Accessories:Cases": {
        "title": "Чехлы для телефонов",
        "keywords": ["чехол", "накладка", "бампер", "книжка"],
        "attributes": ["Бренд", "Модель телефона", "Цвет", "Материал"],
    },
    "Phones:Accessories:Glass": {
        "title": "Защитные стёкла и плёнки",
        "keywords": ["стекло", "защитная плёнка", "защитное стекло", "пленка"],
        "attributes": ["Бренд", "Модель телефона", "Тип"],
    },
    "Electronics:Cables": {
        "title": "Кабели и переходники",
        "keywords": ["кабель", "переходник", "адаптер", "провод", "шнур"],
        "attributes": ["Бренд", "Тип подключения", "Длина", "Цвет"],
    },
    "Electronics:Chargers": {
        "title": "Зарядные устройства",
        "keywords": ["зарядk", "зарядное", "сетевое зарядное", "блок питания", "зу"],
        "attributes": ["Бренд", "Мощность", "Тип подключения", "Гарантия"],
    },
    "Electronics:PowerBanks": {
        "title": "Внешние аккумуляторы",
        "keywords": ["powerbank", "power bank", "внешний аккумулятор", "павербанк"],
        "attributes": ["Бренд", "Ёмкость", "Тип подключения", "Гарантия"],
    },
    "Electronics:Headphones": {
        "title": "Наушники",
        "keywords": ["наушник", "гарнитура", "headphones", "earbuds"],
        "attributes": ["Бренд", "Тип подключения", "Цвет", "Гарантия"],
    },
    "Electronics:Keyboards": {
        "title": "Клавиатуры",
        "keywords": ["клавиатура", "keyboard"],
        "attributes": ["Бренд", "Тип подключения", "Раскладка", "Гарантия"],
    },
    "Electronics:Mice": {
        "title": "Мыши компьютерные",
        "keywords": ["мышь", "мышка", "mouse"],
        "attributes": ["Бренд", "Тип подключения", "Цвет", "Гарантия"],
    },
    "Home:Kitchen": {
        "title": "Товары для кухни",
        "keywords": ["кастрюл", "сковород", "кухон", "посуд", "нож кухонный"],
        "attributes": ["Бренд", "Материал", "Объём"],
    },
    "Beauty:Care": {
        "title": "Уход за собой",
        "keywords": ["крем", "шампунь", "маска для лица", "уход", "бальзам"],
        "attributes": ["Бренд", "Тип кожи", "Объём"],
    },
}

_FALLBACK_ATTRIBUTES = ["Бренд", "Цвет", "Гарантия"]


def load_catalog(path: str | None = None) -> dict[str, dict[str, Any]]:
    """Справочник категорий: встроенный или из JSON-файла.

    Путь берётся из аргумента либо из переменной ``KASPI_CATEGORIES_FILE``.
    Если файл битый или его нет — работаем на встроенной таблице, но пишем
    это в лог, чтобы расхождение не осталось незамеченным.
    """
    source = path or os.environ.get("KASPI_CATEGORIES_FILE")
    if not source:
        return _BUILTIN
    try:
        with open(source, encoding="utf-8") as handle:
            loaded = json.load(handle)
    except (OSError, ValueError) as exc:
        log.warning("Справочник категорий %s не прочитан (%s), берём встроенный", source, exc)
        return _BUILTIN
    if not isinstance(loaded, dict) or not loaded:
        log.warning("Справочник категорий %s пуст или неверного формата", source)
        return _BUILTIN
    return loaded


def suggest(wb_category: str, name: str = "",
            catalog: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Угадать категорию Kaspi по тексту категории и названию товара.

    Возвращает ``{"code", "title", "attributes", "confidence"}``.
    ``confidence`` — ``"high"`` при совпадении по категории WB, ``"low"``
    при совпадении только по названию, ``"none"`` когда ничего не нашли.
    """
    table = catalog if catalog is not None else load_catalog()
    haystack_category = (wb_category or "").lower()
    haystack_name = (name or "").lower()

    best: tuple[str, dict[str, Any], str] | None = None
    for code, meta in table.items():
        for keyword in meta.get("keywords") or []:
            needle = keyword.lower()
            if needle in haystack_category:
                return {
                    "code": code,
                    "title": meta.get("title") or code,
                    "attributes": list(meta.get("attributes") or _FALLBACK_ATTRIBUTES),
                    "confidence": "high",
                }
            if best is None and needle in haystack_name:
                best = (code, meta, "low")

    if best is not None:
        code, meta, confidence = best
        return {
            "code": code,
            "title": meta.get("title") or code,
            "attributes": list(meta.get("attributes") or _FALLBACK_ATTRIBUTES),
            "confidence": confidence,
        }
    return {"code": "", "title": "", "attributes": list(_FALLBACK_ATTRIBUTES), "confidence": "none"}


def options(catalog: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Все категории для выпадающего списка на фронтенде."""
    table = catalog if catalog is not None else load_catalog()
    return sorted(
        (
            {
                "code": code,
                "title": meta.get("title") or code,
                "attributes": list(meta.get("attributes") or _FALLBACK_ATTRIBUTES),
            }
            for code, meta in table.items()
        ),
        key=lambda item: item["title"],
    )
