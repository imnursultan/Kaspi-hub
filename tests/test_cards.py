import pytest

from hub import cards

CARD = {"article": 1, "name": "Товар", "source_url": "https://wb/1", "images": ["https://a/1.webp"]}


def test_create_and_get(conn):
    row = cards.create(conn, "shop-1", CARD)
    assert row["status"] == cards.DRAFT
    assert row["card"]["name"] == "Товар"
    assert cards.get(conn, "shop-1", row["id"])["id"] == row["id"]


def test_tenants_are_isolated(conn):
    row = cards.create(conn, "shop-1", CARD)
    with pytest.raises(cards.CardError):
        cards.get(conn, "shop-2", row["id"])
    assert list(cards.iter_cards(conn, "shop-2")) == []


def test_tenant_cannot_update_or_delete_foreign_card(conn):
    row = cards.create(conn, "shop-1", CARD)
    with pytest.raises(cards.CardError):
        cards.update(conn, "shop-2", row["id"], CARD)
    with pytest.raises(cards.CardError):
        cards.delete(conn, "shop-2", row["id"])
    assert cards.get(conn, "shop-1", row["id"])["id"] == row["id"]


def test_create_requires_tenant(conn):
    with pytest.raises(cards.CardError):
        cards.create(conn, "", CARD)


def test_update_changes_payload_and_name(conn):
    row = cards.create(conn, "shop-1", CARD)
    changed = dict(CARD, name="Новое имя")
    updated = cards.update(conn, "shop-1", row["id"], changed)
    assert updated["name"] == "Новое имя"
    assert updated["card"]["name"] == "Новое имя"


def test_published_card_is_frozen(conn):
    row = cards.create(conn, "shop-1", CARD)
    cards.set_status(conn, "shop-1", row["id"], cards.PUBLISHED)
    with pytest.raises(cards.CardError, match="изменить нельзя"):
        cards.update(conn, "shop-1", row["id"], CARD)


def test_unknown_status_rejected(conn):
    row = cards.create(conn, "shop-1", CARD)
    with pytest.raises(cards.CardError):
        cards.set_status(conn, "shop-1", row["id"], "whatever")


def test_status_error_is_stored(conn):
    row = cards.create(conn, "shop-1", CARD)
    failed = cards.set_status(conn, "shop-1", row["id"], cards.ERROR, "Kaspi отказал")
    assert failed["status"] == cards.ERROR
    assert failed["error"] == "Kaspi отказал"


def test_counts_cover_all_statuses(conn):
    first = cards.create(conn, "shop-1", CARD)
    cards.create(conn, "shop-1", CARD)
    cards.set_status(conn, "shop-1", first["id"], cards.PUBLISHED)
    counts = cards.counts(conn, "shop-1")
    assert counts == {cards.DRAFT: 1, cards.PUBLISHING: 0, cards.PUBLISHED: 1, cards.ERROR: 0}


def test_iter_filters_by_status(conn):
    first = cards.create(conn, "shop-1", CARD)
    cards.create(conn, "shop-1", CARD)
    cards.set_status(conn, "shop-1", first["id"], cards.PUBLISHED)
    published = list(cards.iter_cards(conn, "shop-1", status=cards.PUBLISHED))
    assert [c["id"] for c in published] == [first["id"]]


def test_delete_removes_card(conn):
    row = cards.create(conn, "shop-1", CARD)
    cards.delete(conn, "shop-1", row["id"])
    with pytest.raises(cards.CardError):
        cards.get(conn, "shop-1", row["id"])
