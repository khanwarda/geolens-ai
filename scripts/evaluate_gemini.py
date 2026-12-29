"""Separate offline replay and opt-in, quota-limited Gemini evaluation."""

import argparse
import json
import time
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from src.answers import answer
from src.gemini_service import AskError, DEFAULT_MODEL, parse_intent, settings
from src.weather_service import WeatherRecord, validate_daily

GOLDEN = Path(__file__).resolve().parents[1] / "evals" / "golden.json"
SMOKE = {
    "query": "What was the daily mean temperature in Karachi on 1 June 2024?",
    "expected": {"status": "ready", "language": "english", "cities": ["Karachi"],
                 "operation": "average", "start_date": "2024-06-01", "end_date": "2024-06-01",
                 "threshold_c": None, "threshold_metric": None},
    "outcome": {"values": {"Karachi": 33.2}, "dates": {}, "leaders": []},
}
# Check the rendered answer independently of the returned language tag.
HEADINGS = {
    "english": ("Average temperature", "Highest temperature", "Lowest temperature",
                "Hottest dates", "Coldest dates", "Days with "),
    "roman_urdu": ("Ausat temperature", "Sab se zyada temperature", "Sab se kam temperature",
                   "Sab se garam din", "Sab se thanday din", "Jin dinon mein "),
}


def blank(case, number):
    return dict(case_id=number, query=case["query"], expected_intent=case["expected"],
                expected_outcome=case["outcome"], actual_intent=None, actual_outcome=None,
                answer=None, intent_correct=None, numerical_correct=None,
                language_consistent=None, api_error=None, status="not_run")


def score(row, key, model, *, retry=False):
    """Save only validated fields, local templates and sanitized error categories."""
    try:
        intent = parse_intent(row["query"], key, model, metrics=row, retry=retry)
    except AskError as exc:
        if exc.code == "validation":
            row.update(status="fail", reason="invalid or unverified intent")
        else:
            row.update(status="error", api_error=exc.code, reason=str(exc))
        return
    actual = intent.model_dump(mode="json")
    expected = row["expected_intent"]
    lang = expected["language"]
    row.update(actual_intent=actual, intent_correct=actual == expected,
               language_consistent=intent.language == lang)
    # Avoid any unintended archive calls if dates or cities were misunderstood.
    if any(actual[k] != v for k, v in expected.items() if k != "language"):
        row.update(status="fail", reason="intent mismatch")
        return
    try:
        result = answer(intent, archive_fetch=replay_weather)
    except AskError:
        row.update(status="error", reason="weather data unavailable")
        return
    outcome = result.outcome
    row.update(actual_outcome=outcome, answer=result.text,
               numerical_correct=outcome["values"] == row["expected_outcome"]["values"],
               language_consistent=intent.language == lang and result.text.startswith(HEADINGS[lang]))
    if row["intent_correct"] and row["language_consistent"] and outcome == row["expected_outcome"]:
        row["status"] = "pass"
    else:
        row.update(status="fail", reason="intent, language or outcome mismatch")


def evaluate_case(case, key, model):
    """Single-case check for mocked integration tests."""
    row = blank(case, 1)
    score(row, key, model)
    return row.get("reason", row["status"])


def replay_weather(city, start, end):
    records = json.loads(GOLDEN.with_name("era5_reference.json").read_text())
    record = WeatherRecord(**records[city])
    if record.city != city or record.parameters["models"] != "era5":
        raise ValueError("Unexpected ERA5 reference.")
    validate_daily(record.response, start, end)
    return record


def run(path, *, live=False, key=None, remaining=0, rpm=1, tpm=0, resume=False):
    cases = json.loads(GOLDEN.read_text(encoding="utf-8"))
    rows = [blank(case, n) for n, case in enumerate(cases, 1)]
    report = dict(mode="live" if live else "offline_expected_intent_replay",
                  model=DEFAULT_MODEL if live else None, started_utc=datetime.now(UTC).isoformat(),
                  smoke=blank(SMOKE, "smoke"), cases=rows)
    if live and (not key or remaining < 1 or rpm < 1 or tpm < 1):
        raise ValueError("Missing credential or confirmed quota.")
    # Conservative allowance for this fixed schema, short questions and instructions.
    per_minute = min(rpm, tpm // 2000) if live else 0
    if live and not per_minute:
        raise ValueError("Insufficient confirmed input token budget.")

    pending = [report["smoke"], *rows]
    if resume:
        prior = json.loads(path.read_text(encoding="utf-8"))
        smoke = prior["smoke"]
        if (not live or prior["mode"] != "live" or prior["model"] != DEFAULT_MODEL
                or smoke["status"] != "pass" or smoke["query"] != SMOKE["query"]
                or smoke["actual_intent"] != SMOKE["expected"]
                or smoke["actual_outcome"] != SMOKE["outcome"] or smoke["api_error"]):
            raise ValueError("A matching successful live smoke test is required.")
        if len(rows) != len(prior["cases"]):
            raise ValueError("Golden set changed.")
        for old, new in zip(prior["cases"], rows, strict=True):
            if any(old[k] != new[k] for k in ("case_id", "query", "expected_intent", "expected_outcome")):
                raise ValueError("Golden case changed.")
        report = prior
        rows = report["cases"]
        pending = [row for row in rows if row["status"] == "not_run"]
        if not pending:
            return prior
        report.pop("stop", None)

    delay = max(5.0, 61 / per_minute) if live else 0
    if live and pending:
        if report.get("golden_run"):
            report.setdefault("previous_segments", []).append(report["golden_run"])
        report["golden_run"] = dict(started_utc=datetime.now(UTC).isoformat(),
                                    rpm=rpm, tpm=tpm, request_budget=remaining,
                                    pause_seconds=delay, weather="saved Open-Meteo ERA5")
    def save():
        report["golden_summary"] = {
            label: sum(row["status"] == label for row in rows)
            for label in ("pass", "fail", "error", "not_run")
        }
        report["updated_utc"] = datetime.now(UTC).isoformat()
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temp.replace(path)

    save()
    with ExitStack() as stack:
        if not live:
            client = stack.enter_context(patch("src.gemini_service.genai.Client"))
            mock = client.return_value.__enter__.return_value.models.generate_content
        for i, row in enumerate(pending):
            if live:
                if i >= remaining:
                    report["stop"] = "confirmed daily request budget exhausted"
                    break
                if i:
                    time.sleep(delay)
            else:
                mock.return_value.text = json.dumps(row["expected_intent"])
            row["status"] = "in_progress"
            save()
            start = time.perf_counter()
            score(row, key if live else "offline-mock", DEFAULT_MODEL)
            row["case_ms"] = round((time.perf_counter() - start) * 1000, 2)
            save()
            print(row["case_id"], row["status"], row["api_error"] or "", flush=True)
            if row is report["smoke"] and row["status"] != "pass":
                report["stop"] = "smoke did not pass"
                break
            if row["api_error"] and row["api_error"] not in ("http_502", "http_503", "http_504"):
                report["stop"] = "API error, no automatic retries"
                break
    save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--offline", action="store_true")
    modes.add_argument("--live", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Continue pending cases in live_phase6.json")
    parser.add_argument("--free-tier-confirmed", action="store_true")
    parser.add_argument("--remaining", type=int, default=0, help="Remaining requests including smoke if not resuming")
    parser.add_argument("--rpm", type=int, default=0)
    parser.add_argument("--tpm", type=int, default=0)
    args = parser.parse_args()
    if args.resume and not args.live:
        parser.error("Resume is for live runs only.")
    if args.live:
        key, model = settings()
        if not key or model != DEFAULT_MODEL or not args.free_tier_confirmed:
            parser.error("Confirm free tier, default model and Cloud secret binding first.")
        if args.remaining < 1 or args.rpm < 1 or args.tpm < 2000:
            parser.error("Check remaining requests, RPM and TPM in Google AI Studio.")
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = GOLDEN.with_name("live_phase6.json" if args.resume else f"live_{stamp}.json")
        report = run(path, live=True, key=key, resume=args.resume,
                     remaining=args.remaining, rpm=args.rpm, tpm=args.tpm)
    else:
        report = run(GOLDEN.with_name("offline_replay.json"))
    print(report["mode"], report["golden_summary"])
    return int(report["golden_summary"]["pass"] != len(report["cases"]))


if __name__ == "__main__":
    raise SystemExit(main())
