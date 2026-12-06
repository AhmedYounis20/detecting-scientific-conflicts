"""Shared settings. Change PAIR_ID_PREFIX and the gold pair_id values together."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD_DIR = ROOT / "data" / "gold"
ABSTRACT_DIR = ROOT / "data" / "abstracts"
OUTPUT_DIR = ROOT / "results" / "outputs"
RESULTS_DIR = ROOT / "results"

# Used in data/gold/pairN.json as "{PAIR_ID_PREFIX}-pairN".
PAIR_ID_PREFIX = "younis"

# Exercise 4 generation model. Exercise 1 fallbacks are tried if it returns nothing.
PRIMARY_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODELS = ["openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
TEMPERATURE = 0
MAX_COMPLETION_TOKENS = 4000

CONFLICT_TYPES = [
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
]

# One sentence per label, from the assignment table. Both prompts print these.
# The keys must stay in the same order as CONFLICT_TYPES.
CONFLICT_TYPE_DEFINITIONS = {
    "contradictory_results": (
        "The studies report opposing findings for the same question."
    ),
    "methodological_disagreement": (
        "Differences in methods, data, or experimental setups lead to different conclusions."
    ),
    "replication_failure": (
        "A later study cannot reproduce a result reported by an earlier study."
    ),
    "definition_scope_mismatch": (
        "The apparent conflict comes from different definitions, populations, or conditions."
    ),
    "effect_size_disagreement": (
        "Both studies find an effect in the same direction but estimate very different magnitudes."
    ),
    "outdated_information": (
        "A claim from an earlier paper is challenged by more recent evidence."
    ),
}

STRATEGIES = ["zero_shot", "evidence_comparison"]
OUTPUT_KEYS = ["conflicting_claim", "conflict_type", "explanation"]
