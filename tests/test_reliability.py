"""Phase 7 uses mocked SDK errors and a simulated clock."""
import json
from unittest.mock import MagicMock, Mock

import httpx2
import pytest
from google.genai import errors

from scripts.evaluate_gemini import GOLDEN
from src import gemini_service as service

CASE = json.loads(GOLDEN.read_text())[0]
UNSAFE = "private-error-detail"


@pytest.fixture
def mock_sdk(monkeypatch):
    client = MagicMock()
    sleep = Mock()
    monkeypatch.setattr(service.genai, "Client", client)
    from scripts import retest_phase7
    clock = Mock(wraps=service.time, sleep=sleep)
    monkeypatch.setattr(service, "time", clock)
    monkeypatch.setattr(retest_phase7, "time", clock)
    generate = client.return_value.__enter__.return_value.models.generate_content
    return generate, sleep


def call(metrics):
    return service.parse_intent(CASE["query"], "offline-placeholder", metrics=metrics)


def error(status):
    return errors.APIError(status, {"message": UNSAFE})


@pytest.mark.parametrize("initial", [error(504),
                                     ConnectionResetError(UNSAFE), httpx2.ReadTimeout(UNSAFE),
                                     httpx2.ConnectError(UNSAFE)])
def test_recovers_after_one_retry(mock_sdk, initial):
    generate, sleep = mock_sdk
    generate.side_effect = [initial, MagicMock(text=json.dumps(CASE["expected"]))]
    metrics = {}
    assert call(metrics).operation == "average"
    assert generate.call_count == 2
    sleep.assert_called_once_with(5)
    assert len(metrics["attempts"]) == 2 and UNSAFE not in json.dumps(metrics)


@pytest.mark.parametrize("failure", [error(504), TimeoutError(UNSAFE)])
def test_three_attempts_maximum_and_safe_message(mock_sdk, failure):
    generate, sleep = mock_sdk
    generate.side_effect = failure
    metrics = {}
    with pytest.raises(service.AskError, match="manual filters") as exc:
        call(metrics)
    assert generate.call_count == 3
    assert [c.args[0] for c in sleep.call_args_list] == [5, 10]
    assert UNSAFE not in str(exc.value) + json.dumps(metrics)


@pytest.mark.parametrize("status", [400, 401, 403, 404, 429, 500, 503])
def test_non_retryable_errors(mock_sdk, status):
    generate, sleep = mock_sdk
    generate.side_effect = error(status)
    with pytest.raises(service.AskError) as exc:
        call({})
    assert exc.value.code == f"http_{status}" and UNSAFE not in str(exc.value)
    assert generate.call_count == 1
    sleep.assert_not_called()


def test_429_during_retry_stops_immediately(mock_sdk):
    generate, sleep = mock_sdk
    generate.side_effect = [error(504), error(429)]
    with pytest.raises(service.AskError, match="usage limit"):
        call({})
    assert generate.call_count == 2
    sleep.assert_called_once_with(5)


def test_process_budget_and_spacing(monkeypatch):
    gate = service.RequestPacer()
    now = [0.0]
    monkeypatch.setattr(service.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(service.time, "sleep", lambda delay: now.__setitem__(0, now[0]+delay))
    for _ in range(500):
        gate.reserve()
    assert now[0] == 499 * 5
    with pytest.raises(service.AskError, match="budget"):
        gate.reserve()
    now[0] = 86401
    gate.reserve()
    assert len(gate.sent) == 500


def test_env_key_without_secrets_file_uses_default_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only-placeholder")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    missing = Mock()
    missing.get.side_effect = FileNotFoundError()
    assert service.settings(missing) == ("test-only-placeholder", service.DEFAULT_MODEL)


def test_manual_mode_after_retry_exhaustion(monkeypatch, mock_sdk):
    from streamlit.testing.v1 import AppTest

    generate, sleep = mock_sdk
    generate.side_effect = error(504)
    monkeypatch.setattr("src.ask_ui.settings",
                        lambda secrets=None: ("offline-placeholder", service.DEFAULT_MODEL))
    app = AppTest.from_file(str(GOLDEN.parents[1] / "app.py"), default_timeout=15).run()
    app.text_input[0].set_value(CASE["query"])
    app.button[0].click().run()
    assert not app.exception and not app.text
    assert "timed out" in app.warning[0].value and UNSAFE not in app.warning[0].value
    app.selectbox[0].select("Lahore").run()
    assert not app.exception and len(app.dataframe[0].value) == 30
    assert generate.call_count == 3 and sleep.call_count == 2


def test_followup_only_failed_cases_and_never_overwrites(mock_sdk, tmp_path):
    from scripts import retest_phase7

    generate, _ = mock_sdk
    golden = json.loads(GOLDEN.read_text())
    generate.side_effect = [MagicMock(text=json.dumps(golden[i-1]["expected"])) for i in [4, 5, 17]]
    path = tmp_path / "followup.json"
    result = retest_phase7.follow_up(path, "offline-placeholder")
    assert result["passed"] == 3 and result["attempt_count"] == 3
    assert [c.kwargs["contents"] for c in generate.call_args_list] == [
        golden[i-1]["query"] for i in (4, 5, 17)]
    with pytest.raises(FileExistsError):
        retest_phase7.follow_up(path, "offline-placeholder")
    assert generate.call_count == 3


def test_followup_quota_failure_stops_all_later_questions(mock_sdk, tmp_path):
    from scripts import retest_phase7

    generate, _ = mock_sdk
    generate.side_effect = error(429)
    result = retest_phase7.follow_up(tmp_path / "quota.json", "offline-placeholder")
    assert result["stop"] == "http_429" and result["attempt_count"] == 1
    assert [c["status"] for c in result["cases"]] == ["error", "not_run", "not_run"]
