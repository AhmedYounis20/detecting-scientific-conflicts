# Assignment 1: Detecting scientific conflicts with prompting

This repository compares two prompting strategies on three paper pairs. The model sees each paper's title and abstract. Gold labels, written from the full papers, are in `data/gold/`.

## Setup

Python 3.10 or newer.

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `GROQ_API_KEY`. The key is read from the environment or from `.env`. It is not stored in the code.

The generator is Groq model `openai/gpt-oss-120b` at temperature 0, matching the course exercises. If a call fails, or the reply is empty or cut off before it contains valid JSON, the runner tries `openai/gpt-oss-20b` and then `qwen/qwen3.8-27b`. A finished reply with invalid JSON is kept and marked invalid. It is not sent to another model. A failed run does not replace the previous outputs.

## Reproduce the JSON outputs

From this directory, run the prompts first:

```bash
python -m src.run_prompts
```

`src/run_prompts.py` writes one JSON file per pair and strategy to `results/outputs/`. Each file has `conflicting_claim`, `conflict_type`, and `explanation`. The model used for each call is recorded in `results/run_log.json`.

## Score the outputs by hand

Create `results/manual_scores.json` before you run the evaluation. Read each output file next to the gold label in `data/gold/` and judge the claim and the explanation yourself. One entry is required for every pair and strategy. The key is the pair id, a vertical bar, and the strategy name.

`claim_match` is `yes` when the model's `conflicting_claim` is the disagreement in the gold file, `partial` when it names only the general disagreement, and `no` when it names a different disagreement. `explanation_score` is an integer from 1 (wrong) to 5 (as good as the gold explanation). `notes` is a short reason for that judgment.

```json
{
  "younis-pair1|zero_shot": {
    "claim_match": "yes",
    "explanation_score": 4,
    "notes": "Why this claim judgment and score were given."
  }
}
```

The six keys are `younis-pair1|zero_shot`, `younis-pair1|evidence_comparison`, `younis-pair2|zero_shot`, `younis-pair2|evidence_comparison`, `younis-pair3|zero_shot`, and `younis-pair3|evidence_comparison`. A completed file for the current outputs is already in `results/manual_scores.json`. If you run the prompts again, read the new JSON files and update these three fields before evaluating. The evaluator copies whatever judgments are in the file.

Pair ids use the prefix in `src/config.py` (`PAIR_ID_PREFIX`). If you change it, change the `pair_id` fields in `data/gold/` and the keys in `results/manual_scores.json` to the same prefix.

## Build the comparison table

After the score file exists:

```bash
python -m src.evaluate
```

`src/evaluate.py` reads the gold labels, the model JSON, and `results/manual_scores.json`. It decides `type_match` by comparing `conflict_type` in the model file with `conflict_type` in the gold file. It copies `claim_match`, `explanation_score`, and `notes` from the score file. It then writes `results/comparison.csv`.

Each row of that CSV is one pair and one strategy. The columns are:

| Column | Meaning |
| --- | --- |
| `pair_id`, `strategy` | Which papers and which prompt |
| `model` | The model named in `results/run_log.json` |
| `gold_conflict_type` | The label in the gold file |
| `model_conflict_type` | The label in the model JSON |
| `type_match` | `yes` if those labels are the same string, `no` if they differ, `invalid` if the model JSON failed the checks |
| `claim_match`, `explanation_score`, `notes` | The hand-written judgment |

## How I wrote the report by hand

I Wrote `report/assignment1_report.pdf` myself, in no more than two pages, from the gold labels, my manual scores, and `results/comparison.csv`. I Used the gold files for what the conflict is and where the evidence is. Used the comparison table for one row per pair and strategy. Explained at least one mistake in a model answer, and say whether the abstracts alone were enough.
xx

## Layout

| Path | Contents |
| --- | --- |
| `data/gold/pair1.json`, `pair2.json`, `pair3.json` | Gold labels |
| `data/abstracts/` | Abstract text given to the model, together with the title from the gold file. Pair 1, Paper B is a commentary with no separate abstract, so the file is its opening summary. |
| `src/prompts.py` | Zero-shot prompt and evidence-comparison prompt |
| `src/run_prompts.py` | Groq calls |
| `src/evaluate.py` | Builds `results/comparison.csv` from the gold labels, the model JSON, and the hand-written scores |
| `results/manual_scores.json` | Hand-written claim judgment, explanation score, and notes for each output |
| `results/comparison.csv` | One row per pair and strategy, combining the automatic type check with those scores |
| `papers/` | Open PDFs, kept for later assignments |
| `report/assignment1_report.pdf` | Report written by hand from the gold labels, the scores, and the comparison table.

## Papers

- `papers/carney2010.pdf` — Carney, Cuddy, and Yap (2010), https://doi.org/10.1177/0956797610383437
- `papers/ranehill2015.pdf` — Ranehill et al. (2015), https://doi.org/10.1177/0956797614553946
- `papers/he2017.pdf` — He et al. (2017), https://arxiv.org/pdf/1708.05031
- `papers/dacrema2019.pdf` — Ferrari Dacrema, Cremonesi, and Jannach (2019), https://arxiv.org/pdf/1907.06902
- `papers/jain2019.pdf` — Jain and Wallace (2019), https://arxiv.org/pdf/1902.10186
- `papers/wiegreffe2019.pdf` — Wiegreffe and Pinter (2019), https://arxiv.org/pdf/1908.04626
