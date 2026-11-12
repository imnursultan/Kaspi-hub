import json

from hub import categories


def test_category_match_wins_over_name():
    guess = categories.suggest("Электроника / Наушники", "Кабель USB-C")
    assert guess["code"] == "Electronics:Headphones"
    assert guess["confidence"] == "high"


def test_name_only_match_is_low_confidence():
    guess = categories.suggest("Неизвестная категория", "Кабель USB-C 1 м")
    assert guess["code"] == "Electronics:Cables"
    assert guess["confidence"] == "low"


def test_no_match_still_returns_usable_attributes():
    guess = categories.suggest("Садовый инвентарь", "Лопата штыковая")
    assert guess["code"] == ""
    assert guess["confidence"] == "none"
    assert "Бренд" in guess["attributes"]


def test_custom_catalog_from_file(tmp_path, caplog):
    path = tmp_path / "cats.json"
    path.write_text(json.dumps({
        "My:Code": {"title": "Моя категория", "keywords": ["лопата"], "attributes": ["Бренд"]}
    }), encoding="utf-8")
    catalog = categories.load_catalog(str(path))
    assert categories.suggest("", "Лопата штыковая", catalog)["code"] == "My:Code"


def test_broken_catalog_falls_back_and_warns(tmp_path, caplog):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")
    catalog = categories.load_catalog(str(path))
    assert "Electronics:Cables" in catalog
    assert any("не прочитан" in record.message for record in caplog.records)


def test_missing_catalog_falls_back():
    assert "Electronics:Cables" in categories.load_catalog("/nope/missing.json")


def test_options_sorted_and_complete():
    options = categories.options()
    titles = [o["title"] for o in options]
    assert titles == sorted(titles)
    assert all(o["attributes"] for o in options)
