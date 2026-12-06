"""Run both prompting strategies on all three pairs and save JSON outputs.

Usage (from the project root):
    python -m src.run_prompts
"""

from __future__ import annotations

import json
import os
import shutil
import sys

from src.config import (
    FALLBACK_MODELS,
    MAX_COMPLETION_TOKENS,
    OUTPUT_DIR,
    OUTPUT_KEYS,
    PRIMARY_MODEL,
    RESULTS_DIR,
    ROOT,
    STRATEGIES,
    TEMPERATURE,
)
from src.prompts import SYSTEM_PROMPT, build_user_prompt
from src.records import extract_json, load_gold_pairs


def _load_api_key() -> str:
    try:
        from dotenv import load_dotenv
    except ImportError as exc:
        raise RuntimeError(
            "python-dotenv is not installed. Run: pip install -r requirements.txt"
        ) from exc
    load_dotenv(ROOT / ".env")
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Copy .env.example to .env and add your key, "
            "or set the variable in the shell, then rerun."
        )
    return key


def _reasoning_effort(model: str) -> str:
    return "low" if model.startswith("openai/") else "none"


def complete(client, user_prompt: str) -> tuple[str, str]:
    """Try the primary model, then the fallbacks. Return (text, model).

    A finished reply is returned even when its JSON is invalid, so the scorer
    can record a parse error instead of silently switching models. A cut-off
    reply is kept when the text already contains valid JSON. Other failures
    try the next model.
    """
    import groq

    last_problem = "No model returned a complete answer."
    for model in [PRIMARY_MODEL, *FALLBACK_MODELS]:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=TEMPERATURE,
                reasoning_effort=_reasoning_effort(model),
                max_completion_tokens=MAX_COMPLETION_TOKENS,
            )
            choice = response.choices[0]
            answer = choice.message.content if isinstance(choice.message.content, str) else ""
            if not answer.strip():
                last_problem = f"{model}: empty answer ({choice.finish_reason})."
            else:
                try:
                    extract_json(answer)
                    return answer, model
                except (ValueError, json.JSONDecodeError):
                    if choice.finish_reason == "stop":
                        return answer, model
                    last_problem = f"{model}: cut-off answer without valid JSON ({choice.finish_reason})."
        except groq.AuthenticationError:
            raise RuntimeError("Groq rejected GROQ_API_KEY.") from None
        except groq.APIError as exc:
            last_problem = f"{model}: {type(exc).__name__}: {exc}"
        except (AttributeError, IndexError, TypeError) as exc:
            last_problem = f"{model}: unreadable response ({exc})."
        print(f"  {last_problem} Trying the next model.", file=sys.stderr)
    raise RuntimeError(last_problem)


def _write_log(path, log: list[dict]) -> None:
    path.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    import groq

    key = _load_api_key()
    client = groq.Groq(api_key=key, max_retries=1, timeout=60)
    pairs = load_gold_pairs()
    run_dir = RESULTS_DIR / "_run"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    log: list[dict] = []
    try:
        for gold in pairs:
            pair_id = gold["pair_id"]
            title_a = gold["paper_a"]["title"]
            title_b = gold["paper_b"]["title"]
            for strategy in STRATEGIES:
                print(f"{pair_id} / {strategy}")
                user_prompt = build_user_prompt(
                    strategy, title_a, gold["_abstract_a"], title_b, gold["_abstract_b"]
                )
                reply, model = complete(client, user_prompt)
                try:
                    parsed = extract_json(reply)
                    error = None
                except (ValueError, json.JSONDecodeError) as exc:
                    parsed = {field: None for field in OUTPUT_KEYS}
                    error = str(exc)
                out_name = f"{pair_id}__{strategy}.json"
                (run_dir / out_name).write_text(
                    json.dumps(parsed, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                log.append(
                    {
                        "pair_id": pair_id,
                        "strategy": strategy,
                        "model": model,
                        "temperature": TEMPERATURE,
                        "parse_error": error,
                        "output_file": f"results/outputs/{out_name}",
                    }
                )
                _write_log(run_dir / "run_log.json", log)
                print(f"  model={model} parse_error={error}")
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        for path in run_dir.iterdir():
            if path.name == "run_log.json":
                continue
            shutil.copyfile(path, OUTPUT_DIR / path.name)
        for stale in OUTPUT_DIR.glob("*.raw.txt"):
            stale.unlink()
        _write_log(RESULTS_DIR / "run_log.json", log)
    except Exception:
        print(
            f"Run failed. Previous files in {OUTPUT_DIR} were left unchanged. "
            f"The partial log is in {run_dir}.",
            file=sys.stderr,
        )
        raise
    else:
        shutil.rmtree(run_dir)
    print(f"Wrote {RESULTS_DIR / 'run_log.json'}")


if __name__ == "__main__":
    main()
