import pytest

from hub import ai, cards, http_api, wb

PARSED = {
    "source": "wildberries",
    "article": 221501357,
    "source_url": "https://www.wildberries.ru/catalog/221501357/detail.aspx",
    "name": "Наушники беспроводные TWS",
    "brand": "Soundcore",
    "description": "Описание",
    "characteristics": [{"name": "Цвет", "value": "чёрный"}],
    "images": ["https://basket-15.wbbasket.ru/a/1.webp"],
    "wb_category": "Электроника / Наушники",
    "price_rub": 4299,
}


@pytest.fixture
def no_network(monkeypatch):
    """Сеть Wildberries в тестах не дёргаем."""
    monkeypatch.setattr(wb, "fetch_card", lambda link, *a, **k: dict(PARSED))


def imported(conn):
    status, payload = http_api.handle("POST", "/api/cards/import",
                                      {"link": PARSED["source_url"]}, "shop-1", conn)
    assert status == 201
    return payload["card"]


def test_import_creates_draft_with_category_guess(conn, no_network):
    row = imported(conn)
    assert row["status"] == cards.DRAFT
    card = row["card"]
    assert card["kaspi_category"] == "Electronics:Headphones"
    assert card["kaspi_category_confidence"] == "high"
    assert "Гарантия" in card["required_attributes"]


def test_import_leaves_tenge_price_empty(conn, no_network):
    # Курс и наценка — решение продавца, из рублёвой цены мы её не выводим.
    assert imported(conn)["card"]["price_kzt"] is None


def test_import_requires_link(conn, no_network):
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", "/api/cards/import", {}, "shop-1", conn)
    assert exc.value.status == 400


def test_import_reports_wb_error(conn, monkeypatch):
    def boom(link, *a, **k):
        raise wb.WbError("Товар не найден на Wildberries. Проверьте ссылку.")
    monkeypatch.setattr(wb, "fetch_card", boom)
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", "/api/cards/import", {"link": "x"}, "shop-1", conn)
    assert exc.value.status == 400
    assert "не найден" in exc.value.message


def test_requests_without_tenant_are_rejected(conn):
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("GET", "/api/cards", None, "", conn)
    assert exc.value.status == 401


def test_list_is_scoped_to_tenant(conn, no_network):
    imported(conn)
    _, mine = http_api.handle("GET", "/api/cards", None, "shop-1", conn)
    _, other = http_api.handle("GET", "/api/cards", None, "shop-2", conn)
    assert len(mine["cards"]) == 1
    assert other["cards"] == []


def test_update_rejects_card_without_name(conn, no_network):
    row = imported(conn)
    with pytest.raises(http_api.ApiError, match="название"):
        http_api.handle("PUT", f"/api/cards/{row['id']}",
                        {"card": dict(PARSED, name="  ")}, "shop-1", conn)


def test_update_drops_non_https_images(conn, no_network):
    row = imported(conn)
    _, payload = http_api.handle(
        "PUT", f"/api/cards/{row['id']}",
        {"card": dict(PARSED, images=["https://ok/1.webp", "javascript:alert(1)", "http://x/2.jpg"])},
        "shop-1", conn)
    assert payload["card"]["card"]["images"] == ["https://ok/1.webp"]


def test_update_rejects_overlong_description(conn, no_network):
    row = imported(conn)
    with pytest.raises(http_api.ApiError):
        http_api.handle("PUT", f"/api/cards/{row['id']}",
                        {"card": dict(PARSED, description="x" * 20_001)}, "shop-1", conn)


def test_publish_lists_what_is_missing(conn, no_network):
    row = imported(conn)
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", f"/api/cards/{row['id']}/publish", None, "shop-1", conn)
    assert exc.value.status == 400
    assert "цена в тенге" in exc.value.message


def _ready(conn, row):
    card = dict(row["card"], price_kzt=24900, kaspi_category="Electronics:Headphones")
    return http_api.handle("PUT", f"/api/cards/{row['id']}", {"card": card}, "shop-1", conn)[1]["card"]


def test_publish_without_integration_is_honest(conn, no_network):
    row = _ready(conn, imported(conn))
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", f"/api/cards/{row['id']}/publish", None, "shop-1", conn)
    assert exc.value.status == 501
    # Статус не трогаем: черновик не выдаём за опубликованный товар.
    assert cards.get(conn, "shop-1", row["id"])["status"] == cards.DRAFT


def test_publish_marks_error_when_kaspi_rejects(conn, no_network):
    row = _ready(conn, imported(conn))

    def failing(card):
        raise RuntimeError("502 from Kaspi")

    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", f"/api/cards/{row['id']}/publish", None, "shop-1", conn,
                        publisher=failing)
    assert exc.value.status == 502
    stored = cards.get(conn, "shop-1", row["id"])
    assert stored["status"] == cards.ERROR
    assert stored["error"]


def test_publish_succeeds_with_integration(conn, no_network):
    row = _ready(conn, imported(conn))
    status, payload = http_api.handle(
        "POST", f"/api/cards/{row['id']}/publish", None, "shop-1", conn,
        publisher=lambda card: {"kaspi_id": "K-1"})
    assert status == 200
    assert payload["result"] == {"kaspi_id": "K-1"}


def test_ai_route_returns_suggestion(conn, no_network, monkeypatch):
    monkeypatch.setattr(ai, "enhance",
                        lambda card, fields, lang, options: {"name": "Лучше", "notes": "ок"})
    row = imported(conn)
    status, payload = http_api.handle("POST", f"/api/cards/{row['id']}/ai",
                                      {"fields": ["name"]}, "shop-1", conn)
    assert status == 200
    assert payload["suggestion"]["name"] == "Лучше"
    # Подсказка не применяется автоматически.
    assert cards.get(conn, "shop-1", row["id"])["card"]["name"] == PARSED["name"]


def test_ai_route_reports_outage(conn, no_network, monkeypatch):
    def down(*a, **k):
        raise ai.AiError("ИИ-помощник сейчас недоступен. Попробуйте позже.")
    monkeypatch.setattr(ai, "enhance", down)
    row = imported(conn)
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", f"/api/cards/{row['id']}/ai", {}, "shop-1", conn)
    assert exc.value.status == 503


def test_unknown_route_is_404(conn):
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("GET", "/api/nope", None, "shop-1", conn)
    assert exc.value.status == 404


def test_card_id_must_look_like_an_id(conn):
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("GET", "/api/cards/../../etc/passwd", None, "shop-1", conn)
    assert exc.value.status == 404


def test_categories_and_ai_status_routes(conn):
    _, cats = http_api.handle("GET", "/api/categories", None, "shop-1", conn)
    assert any(c["code"] == "Electronics:Cables" for c in cats["categories"])
    _, status = http_api.handle("GET", "/api/ai/status", None, "shop-1", conn)
    assert isinstance(status["available"], bool)


def test_import_prefills_brand_attribute(conn, no_network):
    chars = imported(conn)["card"]["characteristics"]
    assert chars[0] == {"name": "Бренд", "value": "Soundcore"}


def test_import_does_not_duplicate_existing_brand(conn, monkeypatch):
    with_brand = dict(PARSED, characteristics=[{"name": "Бренд", "value": "Своё"}])
    monkeypatch.setattr(wb, "fetch_card", lambda link, *a, **k: dict(with_brand))
    chars = imported(conn)["card"]["characteristics"]
    assert [c["value"] for c in chars if c["name"] == "Бренд"] == ["Своё"]


def test_import_is_rate_limited_per_tenant(conn, no_network):
    imported(conn)
    with pytest.raises(http_api.ApiError) as exc:
        http_api.handle("POST", "/api/cards/import", {"link": PARSED["source_url"]}, "shop-1", conn)
    assert exc.value.status == 429


def test_rate_limit_does_not_block_other_tenants(conn, no_network):
    imported(conn)
    status, _ = http_api.handle("POST", "/api/cards/import",
                                {"link": PARSED["source_url"]}, "shop-2", conn)
    assert status == 201


@pytest.mark.parametrize("bad", [-1, 10**9, "дорого", True, [5]])
def test_price_is_validated(conn, no_network, bad):
    row = imported(conn)
    with pytest.raises(http_api.ApiError):
        http_api.handle("PUT", f"/api/cards/{row['id']}",
                        {"card": dict(PARSED, price_kzt=bad)}, "shop-1", conn)


@pytest.mark.parametrize("good,expected", [(24900, 24900), ("24900", 24900), (None, None), ("", None)])
def test_price_accepts_sane_values(conn, no_network, good, expected):
    row = imported(conn)
    _, payload = http_api.handle("PUT", f"/api/cards/{row['id']}",
                                 {"card": dict(PARSED, price_kzt=good)}, "shop-1", conn)
    assert payload["card"]["card"]["price_kzt"] == expected


def test_image_list_is_capped(conn, no_network):
    row = imported(conn)
    many = [f"https://cdn/{i}.webp" for i in range(100)]
    _, payload = http_api.handle("PUT", f"/api/cards/{row['id']}",
                                 {"card": dict(PARSED, images=many)}, "shop-1", conn)
    assert len(payload["card"]["card"]["images"]) == http_api.MAX_IMAGES
