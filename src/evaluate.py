"""Compare model JSON with the gold labels and write results/comparison.csv.

Type match is yes, no, or invalid. Claim match and the 1–5 explanation score
come from results/manual_scores.json. Those three fields are written by hand.

Usage (from the project root):
    python -m src.evaluate
"""

from __future__ import annotations

import csv
import json

from src.config import OUTPUT_DIR, RESULTS_DIR, STRATEGIES
from src.records import extract_json, load_gold_pairs

MANUAL_PATH = RESULTS_DIR / "manual_scores.json"
LOG_PATH = RESULTS_DIR / "run_log.json"
CSV_PATH = RESULTS_DIR / "comparison.csv"
CLAIM_VALUES = {"yes", "partial", "no"}
FIELDNAMES = [
    "pair_id",
    "strategy",
    "model",
    "gold_conflict_type",
    "model_conflict_type",
    "type_match",
    "claim_match",
    "explanation_score",
    "notes",
]


def _models_by_call() -> dict[tuple[str, str], str]:
    if not LOG_PATH.exists():
        return {}
    log = json.loads(LOG_PATH.read_text(encoding="utf-8"))
    if not isinstance(log, list):
        raise RuntimeError(f"{LOG_PATH.name} is not a list")
    found = {}
    for entry in log:
        if not isinstance(entry, dict):
            continue
        pair_id = entry.get("pair_id")
        strategy = entry.get("strategy")
        model = entry.get("model")
        if isinstance(pair_id, str) and isinstance(strategy, str) and isinstance(model, str):
            found[(pair_id, strategy)] = model
    return found


def _checked_output(path) -> tuple[dict, str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise RuntimeError(f"{path.name} is not a JSON object")
    try:
        normalized = extract_json(json.dumps(payload))
    except (ValueError, json.JSONDecodeError):
        return payload, "invalid"
    return normalized, "ok"


def _manual_score(manual: dict, key: str) -> dict:
    if key not in manual:
        raise RuntimeError(f"{MANUAL_PATH.name} is missing {key}")
    score = manual[key]
    if not isinstance(score, dict):
        raise RuntimeError(f"{key} is not an object")
    claim = score.get("claim_match")
    if claim not in CLAIM_VALUES:
        raise RuntimeError(f"{key} claim_match must be yes, partial, or no")
    explanation_score = score.get("explanation_score")
    if explanation_score not in {1, 2, 3, 4, 5}:
        raise RuntimeError(f"{key} explanation_score must be an integer from 1 to 5")
    notes = score.get("notes", "")
    if not isinstance(notes, str):
        raise RuntimeError(f"{key} notes must be a string")
    return score


def main() -> None:
    if not MANUAL_PATH.exists():
        raise RuntimeError(f"Missing {MANUAL_PATH}. Score the outputs before evaluating.")
    manual = json.loads(MANUAL_PATH.read_text(encoding="utf-8"))
    if not isinstance(manual, dict):
        raise RuntimeError(f"{MANUAL_PATH.name} is not a JSON object")
    models = _models_by_call()
    rows = []
    expected_keys = set()

    for gold in load_gold_pairs():
        pair_id = gold["pair_id"]
        pair_models = []
        for strategy in STRATEGIES:
            key = f"{pair_id}|{strategy}"
            expected_keys.add(key)
            out_path = OUTPUT_DIR / f"{pair_id}__{strategy}.json"
            if not out_path.exists():
                raise RuntimeError(f"Missing {out_path}. Run python -m src.run_prompts first.")
            payload, status = _checked_output(out_path)
            model_name = models.get((pair_id, strategy), "")
            pair_models.append(model_name)
            if status == "ok":
                score = _manual_score(manual, key)
                model_type = payload["conflict_type"]
                type_match = "yes" if model_type == gold["conflict_type"] else "no"
                claim_match = score["claim_match"]
                explanation_score = score["explanation_score"]
                notes = score["notes"]
            else:
                model_type = payload.get("conflict_type") or ""
                type_match = "invalid"
                claim_match = ""
                explanation_score = ""
                notes = "Output failed the JSON checks, so the manual score was not applied."
                print(f"WARNING: {key} is invalid and was left unscored")
            rows.append(
                {
                    "pair_id": pair_id,
                    "strategy": strategy,
                    "model": model_name,
                    "gold_conflict_type": gold["conflict_type"],
                    "model_conflict_type": model_type,
                    "type_match": type_match,
                    "claim_match": claim_match,
                    "explanation_score": explanation_score,
                    "notes": notes,
                }
            )
            print(f"\n=== {pair_id} / {strategy} ===")
            print(f"model:      {model_name or '(not in run log)'}")
            print(f"gold type:  {gold['conflict_type']}")
            print(f"model type: {model_type}")
            print(f"type match: {type_match}")
        used = {name for name in pair_models if name}
        if len(used) > 1:
            print(f"WARNING: {pair_id} used more than one model: {', '.join(sorted(used))}")

    extra = sorted(set(manual) - expected_keys)
    if extra:
        raise RuntimeError(f"Unused manual score keys: {', '.join(extra)}")

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(rows)
    except PermissionError as exc:
        raise RuntimeError(f"Could not write {CSV_PATH}. Close the file if it is open.") from exc
    print(f"\nWrote {CSV_PATH}")


if __name__ == "__main__":
    main()
