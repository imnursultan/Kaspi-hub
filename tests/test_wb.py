import pytest
import requests

from hub import wb


@pytest.mark.parametrize("link,expected", [
    ("https://www.wildberries.ru/catalog/221501357/detail.aspx", 221501357),
    ("https://www.wildberries.ru/catalog/221501357/detail.aspx?targetUrl=XS", 221501357),
    ("www.wildberries.ru/catalog/12345678/detail.aspx", 12345678),
    ("https://m.wildberries.ru/catalog/999888777/detail.aspx", 999888777),
    ("https://www.wildberries.kz/catalog/221501357/detail.aspx", 221501357),
    ("221501357", 221501357),
    ("  221501357  ", 221501357),
])
def test_parse_article_accepts_known_shapes(link, expected):
    assert wb.parse_article(link) == expected


@pytest.mark.parametrize("link", ["", "   ", "https://ozon.ru/product/123456", "https://www.wildberries.ru/"])
def test_parse_article_rejects_bad_input(link):
    with pytest.raises(wb.WbError):
        wb.parse_article(link)


def test_parse_article_message_is_russian():
    with pytest.raises(wb.WbError) as exc:
        wb.parse_article("https://ozon.ru/product/123456")
    assert "Wildberries" in str(exc.value)


@pytest.mark.parametrize("article,host", [
    (14300000, "basket-01.wbbasket.ru"),
    (22150135, "basket-02.wbbasket.ru"),
    (221501357, "basket-15.wbbasket.ru"),
    (999999999, "basket-21.wbbasket.ru"),
])
def test_basket_host_follows_vol_ranges(article, host):
    assert wb.basket_host(article) == host


def test_image_urls_are_numbered_and_capped():
    urls = wb.image_urls(221501357, 3)
    assert len(urls) == 3
    assert urls[0].endswith("/images/big/1.webp")
    assert "basket-15.wbbasket.ru" in urls[0]
    assert wb.image_urls(221501357, 0) == []
    assert len(wb.image_urls(221501357, 500)) == wb.MAX_IMAGES


def test_normalize_merges_both_sources(wb_detail, wb_meta):
    card = wb.normalize(221501357, wb_detail, wb_meta)
    assert card["name"] == "Наушники беспроводные TWS с шумоподавлением"
    assert card["brand"] == "Soundcore"
    assert card["price_rub"] == 4299
    assert card["wb_category"] == "Электроника / Наушники"
    assert len(card["images"]) == 3
    assert card["source_url"].endswith("/catalog/221501357/detail.aspx")


def test_normalize_drops_empty_and_duplicate_characteristics(wb_detail, wb_meta):
    card = wb.normalize(221501357, wb_detail, wb_meta)
    names = [c["name"] for c in card["characteristics"]]
    assert "Пустое" not in names
    assert names.count("Цвет") == 1
    values = {c["name"]: c["value"] for c in card["characteristics"]}
    assert values["Цвет"] == "чёрный"          # первое значение побеждает
    assert values["Совместимость"] == "iOS, Android"  # список склеен


def test_price_falls_back_to_legacy_field():
    assert wb.normalize(1, {"priceU": 150000}, {})["price_rub"] == 1500
    assert wb.normalize(1, {}, {})["price_rub"] is None


class _FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def json(self):
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


class _FakeSession:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, timeout))
        for fragment, response in self.routes.items():
            if fragment in url:
                if isinstance(response, Exception):
                    raise response
                return response
        return _FakeResponse(None, 404)


def test_fetch_card_combines_endpoints(wb_detail, wb_meta):
    session = _FakeSession({
        "card.wb.ru": _FakeResponse({"data": {"products": [wb_detail]}}),
        "card.json": _FakeResponse(wb_meta),
    })
    card = wb.fetch_card("https://www.wildberries.ru/catalog/221501357/detail.aspx", session)
    assert card["article"] == 221501357
    assert card["description"].startswith("Беспроводные наушники")
    assert all(timeout is not None for _, timeout in session.calls), "каждый запрос с таймаутом"


def test_fetch_card_survives_missing_cdn_metadata(wb_detail):
    session = _FakeSession({
        "card.wb.ru": _FakeResponse({"data": {"products": [wb_detail]}}),
        "card.json": _FakeResponse(None, 404),
    })
    card = wb.fetch_card("221501357", session)
    assert card["name"] == "Наушники беспроводные TWS"  # имя из detail
    assert card["description"] == ""
    assert card["characteristics"] == []


def test_fetch_detail_reports_missing_product():
    session = _FakeSession({"card.wb.ru": _FakeResponse({"data": {"products": []}})})
    with pytest.raises(wb.WbError, match="не найден"):
        wb.fetch_detail(221501357, session)


def test_timeout_becomes_readable_error():
    session = _FakeSession({"card.wb.ru": requests.Timeout("slow")})
    with pytest.raises(wb.WbError, match="вовремя"):
        wb.fetch_detail(221501357, session)


def test_connection_error_becomes_readable_error():
    session = _FakeSession({"card.wb.ru": requests.ConnectionError("down")})
    with pytest.raises(wb.WbError, match="связаться"):
        wb.fetch_detail(221501357, session)
