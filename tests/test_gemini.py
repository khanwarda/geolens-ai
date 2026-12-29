"""Offline only. Mock predictions test the wiring, never model performance."""

import json
from unittest.mock import MagicMock, Mock

import pytest
import requests
from google.genai import errors
from streamlit.testing.v1 import AppTest

from scripts.evaluate_gemini import GOLDEN, evaluate_case
from src import answers, gemini_service as service
from src.answers import answer
from src.gemini_service import AskError, DEFAULT_MODEL, parse_intent
from src.weather_service import WeatherError, WeatherRecord, validate_daily

CASES = json.loads(GOLDEN.read_text(encoding="utf-8"))
SAMPLE = CASES[0]
QUESTION = SAMPLE["query"]
DUMMY = "test-only-placeholder"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delattr(requests.sessions.Session, "request")
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def sdk(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(service.genai, "Client", client)
    return client.return_value.__enter__.return_value.models.generate_content


def predict(sdk, **changes):
    sdk.return_value.text = json.dumps({**SAMPLE["expected"], **changes})


def test_sdk_structured_request_without_network(monkeypatch):
    # Use the installed SDK's real schema serialization, intercept at HTTP transport.
    import httpx2

    sent = []

    def send(client, request, **kwargs):
        sent.append(request)
        return httpx2.Response(200, request=request, json={"candidates": [{
            "content": {"role": "model", "parts": [{"text": json.dumps(SAMPLE["expected"])}]},
            "finishReason": "STOP",
        }]})

    monkeypatch.setattr(httpx2.Client, "send", send)
    assert parse_intent(QUESTION, DUMMY).operation == "average"
    assert len(sent) == 1 and DEFAULT_MODEL in str(sent[0].url)
    assert sent[0].url.host == "generativelanguage.googleapis.com"
    assert sent[0].url.scheme == "https" and sent[0].method == "POST"
    assert sent[0].headers.get("x-goog-api-key") == DUMMY
    assert DUMMY not in str(sent[0].url) and DUMMY.encode() not in sent[0].content
    payload = json.loads(sent[0].content)
    assert payload["generationConfig"]["responseMimeType"] == "application/json"
    assert payload["generationConfig"]["responseJsonSchema"]["additionalProperties"] is False
    assert payload["contents"][0]["parts"] == [{"text": QUESTION}]
    assert not payload.get("tools")


def test_config_priority_and_model_override(monkeypatch, sdk):
    secrets = {"GEMINI_API_KEY": DUMMY, "GEMINI_MODEL": "model-from-secrets"}
    assert service.settings(secrets) == (DUMMY, "model-from-secrets")
    monkeypatch.setenv("GEMINI_MODEL", "model-from-environment")
    predict(sdk)
    parse_intent(QUESTION, *service.settings(secrets))
    assert sdk.call_args.kwargs["model"] == "model-from-environment"
    assert sdk.call_args.kwargs["config"].automatic_function_calling.disable
    assert sdk.call_count == 1


def test_no_key_or_invalid_question_never_calls_model(sdk):
    assert service.settings() == ("", DEFAULT_MODEL)
    for question, key in [(QUESTION, ""), ("  ", DUMMY), ("a" * 501, DUMMY)]:
        with pytest.raises(AskError):
            parse_intent(question, key)
    sdk.assert_not_called()


@pytest.mark.parametrize("raw", [None, "", "not json", "{}", "[]"])
def test_bad_json(sdk, raw):
    sdk.return_value.text = raw
    with pytest.raises(AskError, match="verified"):
        parse_intent(QUESTION, DUMMY)


@pytest.mark.parametrize("changes", [
    dict(cities=[]), dict(cities=["Multan"]), dict(cities=["Lahore", "Lahore"]),
    dict(cities=["Islamabad"]), dict(start_date="2024-02-30"), dict(end_date="2024-05-01"),
    dict(start_date="1930-06-01"), dict(end_date="2999-01-01"),
    dict(language="other"), dict(operation="eval"), dict(code="print('unsafe')"),
    dict(answer=123), dict(threshold_c=30), dict(operation="days_above"),
    dict(operation="days_above", threshold_c=True, threshold_metric="max"),
    dict(operation="days_above", threshold_c=float("inf"), threshold_metric="max"),
    dict(operation="days_above", threshold_c="40", threshold_metric="mean"),
])
def test_rejects_non_allowlisted_or_inconsistent_intent(sdk, changes):
    predict(sdk, **changes)
    with pytest.raises(AskError):
        parse_intent(QUESTION, DUMMY)


@pytest.mark.parametrize("status,query,language,fragment", [
    ("ambiguous", "Karachi ka temperature?", "roman_urdu", "mahina"),
    ("unsupported", "Rain in Multan?", "english", "historical Celsius"),
    ("out_of_scope", "Write code for me", "english", "only"),
])
def test_non_ready_queries_never_load_weather(monkeypatch, sdk, status, query, language, fragment):
    load = Mock(side_effect=AssertionError("weather was requested"))
    monkeypatch.setattr(answers, "saved_frames", load)
    monkeypatch.setattr(answers, "fetch_temperatures", load)
    predict(sdk, status=status, cities=[], operation=None, language=language, start_date=None, end_date=None)
    result = answer(parse_intent(query, DUMMY))
    assert fragment in result.text and result.outcome is None
    load.assert_not_called()


@pytest.mark.parametrize("error,message", [
    (errors.APIError(429, {"message": DUMMY}), "limit"),
    (errors.APIError(403, {"message": DUMMY}), "access"),
    (errors.APIError(404, {"message": DUMMY}), "access"),
    (errors.APIError(503, {"message": DUMMY}), "unavailable"),
    (ValueError(DUMMY), "connect"),
])
def test_safe_errors_no_retry(sdk, error, message):
    sdk.side_effect = error
    with pytest.raises(AskError, match=message) as caught:
        parse_intent(QUESTION, DUMMY)
    assert DUMMY not in str(caught.value)
    assert sdk.call_count == 1


def test_weather_failure_cannot_return_a_number(monkeypatch, sdk):
    predict(sdk)
    monkeypatch.setattr(answers, "saved_frames", Mock(side_effect=WeatherError("missing")))
    with pytest.raises(AskError, match="unavailable"):
        answer(parse_intent(QUESTION, DUMMY))


@pytest.mark.parametrize("case", CASES, ids=[f"mock-{i}" for i in range(1, len(CASES)+1)])
def test_golden_replay_against_real_era5_snapshots(case, monkeypatch, sdk):
    records = json.loads(GOLDEN.with_name("era5_reference.json").read_text())

    def replay(city, start, end):
        record = WeatherRecord(**records[city])
        assert record.parameters["models"] == "era5"
        validate_daily(record.response, start, end)
        return record

    monkeypatch.setattr(answers, "fetch_temperatures", replay)
    sdk.return_value.text = json.dumps(case["expected"])
    assert evaluate_case(case, DUMMY, DEFAULT_MODEL) == "pass"
    assert sdk.call_count == 1
    assert sdk.call_args.kwargs["contents"] == case["query"]


def test_form_manual_mode_and_mock_submission(monkeypatch, sdk):
    app = AppTest.from_file(str(GOLDEN.parents[1] / "app.py"), default_timeout=15)
    monkeypatch.setattr("src.ask_ui.settings", lambda secrets=None: ("", DEFAULT_MODEL))
    app.run()
    assert not app.exception and app.text_input[0].disabled and len(app.dataframe) == 1
    sdk.assert_not_called()
    monkeypatch.setattr("src.ask_ui.settings", lambda secrets=None: (DUMMY, DEFAULT_MODEL))
    app.run()
    predict(sdk, language="roman_urdu")
    app.text_input[0].set_value(CASES[1]["query"])
    app.button[0].click().run()
    assert not app.exception and "Ausat temperature" in app.text[0].value
    assert "Karachi — 32.00 °C" in app.text[0].value
    app.selectbox[0].select("Islamabad").run()
    assert sdk.call_count == 1 and len(app.dataframe) == 1
    sdk.return_value.text = "invalid"
    app.button[0].click().run()
    assert not app.exception and app.warning and not app.text and len(app.dataframe) == 1


@pytest.mark.parametrize("query", [
    "How many days in Karachi above 42°C in June 2024?",
    "How many days in Karachi above 40°F in June 2024?",
    "How many days in Karachi >= 40°C in June 2024?",
    "How many hot days in Karachi in June 2024?",
])
def test_guard_against_guessed_or_incompatible_threshold(sdk, query):
    predict(sdk, operation="days_above", threshold_c=40, threshold_metric="max")
    with pytest.raises(AskError):
        parse_intent(query, DUMMY)


def test_zero_count_and_english_template(sdk):
    predict(sdk, operation="days_above", threshold_c=40, threshold_metric="max")
    result = answer(parse_intent("Karachi daily highs above 40°C in June 2024?", DUMMY))
    assert "Days with daily high above 40 °C" in result.text
    assert "Karachi — 0 days" in result.text and result.source == "saved"


def test_mock_response_mismatch_fails_evaluation_without_weather(sdk, monkeypatch):
    monkeypatch.setattr(answers, "saved_frames", Mock(side_effect=AssertionError()))
    predict(sdk, operation="maximum")
    assert evaluate_case(SAMPLE, DUMMY, DEFAULT_MODEL) == "intent mismatch"
