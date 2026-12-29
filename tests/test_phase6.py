"""No real network calls. Simulate the live runner's safety checks."""

import json
from unittest.mock import MagicMock

import pytest
from google.genai import errors

from scripts import evaluate_gemini as runner
from src import gemini_service

DUMMY = "offline-placeholder-only"


@pytest.fixture
def simulate(monkeypatch, tmp_path):
    client = MagicMock()
    monkeypatch.setattr(gemini_service.genai, "Client", client)
    generate = client.return_value.__enter__.return_value.models.generate_content
    monkeypatch.setattr(runner.time, "sleep", MagicMock())
    path = tmp_path / "mock.json"

    def run(remaining=19):
        report = runner.run(path, live=True, key=DUMMY, remaining=remaining, rpm=5, tpm=10000)
        assert DUMMY not in path.read_text()
        assert json.loads(path.read_text()) == report
        return report

    return generate, run


def response(case, **overrides):
    return MagicMock(text=json.dumps({**case["expected"], **overrides}))


def test_failed_smoke_stops_before_golden(simulate):
    generate, run = simulate
    generate.side_effect = errors.APIError(403, {"message": DUMMY})
    report = run()
    assert report["smoke"]["api_error"] == "http_403"
    assert report["golden_summary"]["not_run"] == 18
    assert generate.call_count == 1


def test_rate_limit_stops_and_preserves_earlier_results(simulate):
    generate, run = simulate
    first = json.loads(runner.GOLDEN.read_text())[0]
    generate.side_effect = [response(runner.SMOKE), response(first),
                            errors.APIError(429, {"message": DUMMY})]
    report = run()
    assert report["smoke"]["status"] == "pass"
    assert report["cases"][0]["actual_outcome"]["values"] == {"Karachi": 32.0}
    assert report["cases"][1]["api_error"] == "http_429"
    assert report["golden_summary"] == {"pass": 1, "fail": 0, "error": 1, "not_run": 16}
    assert generate.call_count == 3


def test_budget_includes_smoke(simulate):
    generate, run = simulate
    generate.return_value = response(runner.SMOKE)
    report = run(remaining=1)
    assert report["smoke"]["status"] == "pass"
    assert report["golden_summary"]["not_run"] == 18
    assert generate.call_count == 1


def test_language_scored_separately_from_numbers(simulate):
    generate, run = simulate
    first = json.loads(runner.GOLDEN.read_text())[0]
    generate.side_effect = [response(runner.SMOKE), response(first, language="roman_urdu")]
    row = run(remaining=2)["cases"][0]
    assert row["status"] == "fail"
    assert row["numerical_correct"] is True and row["language_consistent"] is False


def test_missing_budget_never_sends_request(simulate):
    generate, run = simulate
    with pytest.raises(ValueError):
        run(remaining=0)
    generate.assert_not_called()


def test_resume_skips_passed_smoke_and_limits_pending_cases(simulate, tmp_path):
    generate, run = simulate
    first = json.loads(runner.GOLDEN.read_text())[0]
    generate.side_effect = [response(runner.SMOKE), response(first)]
    initial = run(remaining=1)
    report = runner.run(tmp_path / "mock.json", live=True, key=DUMMY, remaining=1,
                        rpm=5, tpm=10000, resume=True)
    assert report["smoke"] == initial["smoke"]
    assert generate.call_count == 2 and generate.call_args.kwargs["contents"] == first["query"]
    assert report["golden_summary"]["pass"] == 1
    assert report["golden_summary"]["not_run"] == 17


def test_resume_rejects_failed_smoke(simulate, tmp_path):
    generate, run = simulate
    generate.side_effect = errors.APIError(429, {"message": DUMMY})
    run()
    with pytest.raises(ValueError):
        runner.run(tmp_path / "mock.json", live=True, key=DUMMY, remaining=18,
                   rpm=5, tpm=10000, resume=True)
    assert generate.call_count == 1


def test_gateway_timeout_is_recorded_without_repeating_the_question(simulate):
    generate, run = simulate
    cases = json.loads(runner.GOLDEN.read_text())
    generate.side_effect = [response(runner.SMOKE), errors.APIError(504, {"message": DUMMY}),
                            response(cases[1])]
    report = run(remaining=3)
    first, second = report["cases"][:2]
    assert first["api_error"] == "http_504" and first["actual_outcome"] is None
    assert second["status"] == "pass"
    assert generate.call_count == 3
    assert runner.time.sleep.call_count == 2
    assert all(call.args[0] >= 5 for call in runner.time.sleep.call_args_list)
