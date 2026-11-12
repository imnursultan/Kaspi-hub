"""Чтение карточек товара с Wildberries.

Публичные данные карточки WB лежат в двух местах:

* ``card.wb.ru``        — цена, рейтинг, число фото;
* ``basket-NN.wbbasket.ru`` — название, описание, характеристики, категория.

Модуль склеивает оба ответа в один словарь, понятный остальному проекту.
Сеть здесь — только чтение, всегда с таймаутом и без повторов без предела.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urlparse

import requests

log = logging.getLogger(__name__)

DETAIL_URL = "https://card.wb.ru/cards/v2/detail"
DEFAULT_TIMEOUT = 10.0
MAX_IMAGES = 30

# Карточка WB раскладывается по «корзинам» по диапазону vol = артикул // 100000.
# Таблица задаётся границами: (последний vol, номер корзины). WB периодически
# добавляет корзины, поэтому всё, что выше последней границы, уходит в _LAST_BASKET.
_BASKET_RANGES: tuple[tuple[int, int], ...] = (
    (143, 1), (287, 2), (431, 3), (719, 4), (1007, 5), (1061, 6),
    (1115, 7), (1169, 8), (1313, 9), (1601, 10), (1655, 11), (1919, 12),
    (2045, 13), (2189, 14), (2405, 15), (2621, 16), (2837, 17), (3053, 18),
    (3269, 19), (3485, 20),
)
_LAST_BASKET = 21

_ARTICLE_RE = re.compile(r"(\d{6,12})")


class WbError(Exception):
    """Ошибка, которую можно показать продавцу как есть (текст на русском)."""


def parse_article(link: str) -> int:
    """Достать артикул (nmId) из ссылки WB или из самого номера.

    Понимает ``wildberries.ru/catalog/<nm>/detail.aspx``, мобильные и
    национальные домены (``.by``, ``.kz``), ссылку с параметрами и голый номер.
    """
    if not isinstance(link, str) or not link.strip():
        raise WbError("Пустая ссылка. Вставьте ссылку на товар с Wildberries.")

    raw = link.strip()
    if raw.isdigit():
        return _validated(int(raw))

    parsed = urlparse(raw if "//" in raw else f"https://{raw}")
    host = (parsed.hostname or "").lower()
    if "wildberries" not in host and "wb.ru" not in host:
        raise WbError("Это не ссылка на Wildberries. Поддерживаются только товары с WB.")

    catalog = re.search(r"/catalog/(\d{6,12})", parsed.path)
    if catalog:
        return _validated(int(catalog.group(1)))

    found = _ARTICLE_RE.search(parsed.path) or _ARTICLE_RE.search(parsed.query or "")
    if found:
        return _validated(int(found.group(1)))
    raise WbError("В ссылке нет артикула товара. Скопируйте адрес карточки товара целиком.")


def _validated(article: int) -> int:
    if article <= 0:
        raise WbError("Некорректный артикул товара.")
    return article


def basket_host(article: int) -> str:
    """Имя хоста CDN, на котором лежат медиа этого артикула."""
    vol = article // 100_000
    for last_vol, basket in _BASKET_RANGES:
        if vol <= last_vol:
            return f"basket-{basket:02d}.wbbasket.ru"
    return f"basket-{_LAST_BASKET}.wbbasket.ru"


def _base_path(article: int) -> str:
    host = basket_host(article)
    return f"https://{host}/vol{article // 100_000}/part{article // 1_000}/{article}"


def image_urls(article: int, count: int) -> list[str]:
    """Прямые ссылки на фотографии товара, в порядке с карточки WB."""
    safe = max(0, min(int(count or 0), MAX_IMAGES))
    base = _base_path(article)
    return [f"{base}/images/big/{i}.webp" for i in range(1, safe + 1)]


def _session(session: requests.Session | None) -> requests.Session:
    if session is not None:
        return session
    fresh = requests.Session()
    fresh.headers.update({
        "Accept": "application/json",
        "User-Agent": "KaspiHub/1.0 (+https://pilothub.kz)",
    })
    return fresh


def _get_json(session: requests.Session, url: str, timeout: float, **params: Any) -> dict:
    try:
        response = session.get(url, params=params or None, timeout=timeout)
    except requests.Timeout as exc:
        raise WbError("Wildberries не ответил вовремя. Попробуйте ещё раз через минуту.") from exc
    except requests.RequestException as exc:
        log.warning("WB request failed: %s", exc)
        raise WbError("Не удалось связаться с Wildberries. Попробуйте позже.") from exc

    if response.status_code == 404:
        raise WbError("Товар не найден на Wildberries. Проверьте ссылку.")
    if response.status_code >= 400:
        log.warning("WB %s answered %s", url, response.status_code)
        raise WbError("Wildberries отклонил запрос. Попробуйте позже.")
    try:
        return response.json()
    except ValueError as exc:
        raise WbError("Wildberries вернул неожиданный ответ.") from exc


def fetch_detail(article: int, session: requests.Session | None = None,
                 timeout: float = DEFAULT_TIMEOUT) -> dict:
    """Цена, рейтинг и число фото с card.wb.ru."""
    data = _get_json(
        _session(session), DETAIL_URL, timeout,
        appType=1, curr="rub", dest=-1257786, spp=30, nm=article,
    )
    products = ((data.get("data") or {}).get("products")) or []
    if not products:
        raise WbError("Товар не найден на Wildberries. Проверьте ссылку.")
    return products[0]


def fetch_meta(article: int, session: requests.Session | None = None,
               timeout: float = DEFAULT_TIMEOUT) -> dict:
    """Название, описание, характеристики и категория с CDN WB."""
    return _get_json(_session(session), f"{_base_path(article)}/info/ru/card.json", timeout)


def _price_rub(product: dict) -> int | None:
    """Актуальная цена в рублях. WB отдаёт копейки, местами в разных полях."""
    for size in product.get("sizes") or []:
        price = (size.get("price") or {}).get("product")
        if price:
            return int(price) // 100
    for key in ("salePriceU", "priceU"):
        if product.get(key):
            return int(product[key]) // 100
    return None


def _characteristics(meta: dict) -> list[dict]:
    """Характеристики товара, без служебных и пустых значений."""
    out: list[dict] = []
    seen: set[str] = set()
    groups = meta.get("grouped_options") or []
    flat = list(meta.get("options") or [])
    for group in groups:
        flat.extend(group.get("options") or [])
    for option in flat:
        name = (option.get("name") or "").strip()
        value = option.get("value")
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value if v)
        value = str(value or "").strip()
        if not name or not value or name in seen:
            continue
        seen.add(name)
        out.append({"name": name, "value": value})
    return out


def normalize(article: int, detail: dict, meta: dict) -> dict:
    """Свести оба ответа WB к одному словарю карточки."""
    name = (meta.get("imt_name") or detail.get("name") or "").strip()
    subject = (meta.get("subj_name") or "").strip()
    root = (meta.get("subj_root_name") or "").strip()
    selling = meta.get("selling") or {}
    brand = (detail.get("brand") or selling.get("brand_name") or "").strip()
    return {
        "source": "wildberries",
        "article": article,
        "source_url": f"https://www.wildberries.ru/catalog/{article}/detail.aspx",
        "name": name,
        "brand": brand,
        "description": (meta.get("description") or "").strip(),
        "characteristics": _characteristics(meta),
        "images": image_urls(article, detail.get("pics") or 0),
        "wb_category": " / ".join(part for part in (root, subject) if part),
        "wb_subject": subject,
        "price_rub": _price_rub(detail),
        "rating": detail.get("reviewRating") or detail.get("rating"),
        "feedbacks": detail.get("feedbacks"),
    }


def fetch_card(link: str, session: requests.Session | None = None,
               timeout: float = DEFAULT_TIMEOUT) -> dict:
    """Главная точка входа: ссылка на товар WB -> словарь карточки."""
    article = parse_article(link)
    shared = _session(session)
    detail = fetch_detail(article, shared, timeout)
    try:
        meta = fetch_meta(article, shared, timeout)
    except WbError:
        # Описание и характеристики лежат на CDN и иногда недоступны.
        # Цена и название уже есть — отдаём карточку без них, а не падаем.
        log.info("WB meta unavailable for %s, returning detail only", article)
        meta = {}
    return normalize(article, detail, meta)
