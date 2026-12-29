"""One separate live follow-up of the three Phase 6 transport failures."""

import argparse
import json
import time
from datetime import UTC, datetime

from scripts.evaluate_gemini import GOLDEN, blank, score
from src.gemini_service import DEFAULT_MODEL, settings


def follow_up(destination, key):
    baseline = json.loads(GOLDEN.with_name("live_phase6.json").read_text())
    golden = json.loads(GOLDEN.read_text())
    failed = [r for r in baseline["cases"] if r["status"] != "pass"]
    if (not key or baseline["model"] != DEFAULT_MODEL
            or [r["case_id"] for r in failed] != [4, 5, 17]):
        raise ValueError("Check configuration and original cases.")
    rows = []
    for original in failed:
        i = original["case_id"]
        row = blank(golden[i-1], i)
        if any(row[k] != original[k] for k in ("query", "expected_intent", "expected_outcome")):
            raise ValueError("Golden references changed.")
        row.update(original_error=original["api_error"], expected_answer=original["expected_answer"])
        rows.append(row)
    report = dict(mode="targeted_live_follow_up", baseline="live_phase6.json",
                  model=DEFAULT_MODEL, started_utc=datetime.now(UTC).isoformat(),
                  cases=rows, weather="saved Open-Meteo ERA5", max_retries=2)

    def save():
        report["updated_utc"] = datetime.now(UTC).isoformat()
        temp = destination.with_suffix(".tmp")
        temp.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        temp.replace(destination)

    # Never overwrite an earlier experiment or an interrupted run.
    destination.touch(exist_ok=False)
    for index, row in enumerate(rows):
        if index:
            time.sleep(5)
        row["status"] = "in_progress"
        save()
        start = time.perf_counter()
        score(row, key, DEFAULT_MODEL, retry=True)
        row["case_ms"] = round((time.perf_counter()-start)*1000, 2)
        print(row["case_id"], row["status"], len(row.get("attempts", [])),
              row["api_error"] or "", flush=True)
        save()
        if row["api_error"] not in (None, "http_504", "connection_error"):
            report["stop"] = row["api_error"]
            break
    report["attempt_count"] = sum(len(r.get("attempts", [])) for r in rows)
    report["passed"] = sum(r["status"] == "pass" for r in rows)
    save()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.parse_args()
    key, model = settings()
    if not key or model != DEFAULT_MODEL:
        parser.error("Check the secret binding and Gemini model.")
    path = GOLDEN.with_name("phase7_followup.json")
    if path.exists():
        parser.error("The targeted report already exists. No requests sent.")
    follow_up(path, key)
