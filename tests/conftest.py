import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def _load(name):
    with open(FIXTURES / name, encoding="utf-8") as handle:
        return json.load(handle)


@pytest.fixture
def wb_detail():
    return _load("wb_detail.json")


@pytest.fixture
def wb_meta():
    return _load("wb_meta.json")


@pytest.fixture
def conn():
    from hub import cards
    connection = cards.connect(":memory:")
    yield connection
    connection.close()


@pytest.fixture(autouse=True)
def reset_import_throttle():
    """Лимит на разбор ссылок — глобальный; между тестами его сбрасываем."""
    from hub import http_api
    http_api._last_import.clear()
    yield
    http_api._last_import.clear()
