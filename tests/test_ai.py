import json
import types

import pytest

from hub import ai

CARD = {
    "name": "Наушники TWS",
    "brand": "Soundcore",
    "wb_category": "Электроника / Наушники",
    "description": "Хорошие наушники",
    "characteristics": [{"name": "Цвет", "value": "чёрный"}],
}
OPTIONS = [{"code": "Electronics:Headphones", "title": "Наушники", "attributes": ["Бренд", "Цвет"]}]


class _Block:
    def __init__(self, text):
        self.type = "text"
        self.text = text


class _FakeClient:
    """Подмена SDK: запоминает запрос и отдаёт заготовленный ответ."""

    def __init__(self, payload, stop_reason="end_turn", raises=None):
        self.payload = payload
        self.stop_reason = stop_reason
        self.raises = raises
        self.request = None
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.request = kwargs
        if self.raises is not None:
            raise self.raises
        return types.SimpleNamespace(
            content=[_Block(json.dumps(self.payload, ensure_ascii=False))],
            stop_reason=self.stop_reason,
        )


def test_enhance_returns_parsed_fields():
    client = _FakeClient({"name": "Наушники Soundcore с шумоподавлением", "notes": "проверьте цвет"})
    out = ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)
    assert out["name"].startswith("Наушники Soundcore")
    assert out["notes"]


def test_request_pins_model_and_schema():
    client = _FakeClient({"name": "x", "notes": ""})
    ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)
    req = client.request
    assert req["model"] == ai.MODEL
    schema = req["output_config"]["format"]["schema"]
    assert schema["additionalProperties"] is False
    assert "name" in schema["properties"]
    assert "description" not in schema["properties"]  # просили только название
    assert req["output_config"]["effort"] == ai.EFFORT


def test_category_choices_are_constrained_to_catalog():
    client = _FakeClient({"category_code": "Electronics:Headphones", "notes": ""})
    ai.enhance(CARD, ("category",), "русский", OPTIONS, client=client)
    enum = client.request["output_config"]["format"]["schema"]["properties"]["category_code"]["enum"]
    assert enum == ["Electronics:Headphones"]


def test_prompt_carries_source_data():
    client = _FakeClient({"name": "x", "notes": ""})
    ai.enhance(CARD, ("name",), "казахский", OPTIONS, client=client)
    prompt = client.request["messages"][0]["content"]
    assert "Soundcore" in prompt
    assert "Цвет: чёрный" in prompt
    assert "казахский" in prompt


def test_refusal_is_reported():
    client = _FakeClient({"name": "x"}, stop_reason="refusal")
    with pytest.raises(ai.AiError, match="отказался"):
        ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)


def test_api_failure_is_wrapped():
    client = _FakeClient(None, raises=RuntimeError("500 upstream"))
    with pytest.raises(ai.AiError, match="недоступен"):
        ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)


def test_api_failure_does_not_leak_details():
    client = _FakeClient(None, raises=RuntimeError("key sk-ant-secret rejected"))
    with pytest.raises(ai.AiError) as exc:
        ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)
    assert "sk-ant" not in str(exc.value)


def test_non_json_answer_is_reported():
    client = _FakeClient(None)
    client.payload = None

    def create(**kwargs):
        return types.SimpleNamespace(content=[_Block("не json")], stop_reason="end_turn")

    client.beta.messages.create = create
    with pytest.raises(ai.AiError, match="неожиданном виде"):
        ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)


def test_empty_answer_is_reported():
    def create(**kwargs):
        return types.SimpleNamespace(content=[], stop_reason="end_turn")

    client = _FakeClient(None)
    client.beta.messages.create = create
    with pytest.raises(ai.AiError, match="пустой"):
        ai.enhance(CARD, ("name",), "русский", OPTIONS, client=client)


def test_unknown_field_rejected():
    with pytest.raises(ai.AiError, match="Неизвестное поле"):
        ai.enhance(CARD, ("price",), "русский", OPTIONS, client=_FakeClient({}))


def test_no_fields_rejected():
    with pytest.raises(ai.AiError):
        ai.enhance(CARD, (), "русский", OPTIONS, client=_FakeClient({}))


def test_available_reads_env(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert ai.available() is False
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    assert ai.available() is True


def test_enhance_without_key_does_not_call_network(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ai.AiError, match="не настроен"):
        ai.enhance(CARD, ("name",), "русский", OPTIONS)
