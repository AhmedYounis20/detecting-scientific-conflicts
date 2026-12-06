"""Two prompting strategies. Only the instruction changes; the paper text does not."""

from src.config import CONFLICT_TYPE_DEFINITIONS, CONFLICT_TYPES

SYSTEM_PROMPT = (
    "You compare two scientific papers. Return a single JSON object and no other text."
)

if list(CONFLICT_TYPE_DEFINITIONS) != CONFLICT_TYPES:
    raise RuntimeError("CONFLICT_TYPE_DEFINITIONS must list the same labels as CONFLICT_TYPES, in the same order.")

_TYPE_GUIDE = "\n".join(
    f"- {label}: {CONFLICT_TYPE_DEFINITIONS[label]}" for label in CONFLICT_TYPES
)

_OUTPUT_RULES = f"""Return only a JSON object with these keys:
- conflicting_claim: the main claim on which the papers disagree
- conflict_type: exactly one of the labels below
- explanation: two to four sentences explaining the disagreement
{_TYPE_GUIDE}
Use only the text below. Do not add markdown."""

_PAPER_BLOCK = """Paper A ({title_a}):
{abstract_a}

Paper B ({title_b}):
{abstract_b}"""


def zero_shot_prompt(title_a: str, abstract_a: str, title_b: str, abstract_b: str) -> str:
    """Direct instruction, with no example and no requested comparison steps."""
    instruction = (
        "Identify the main scientific conflict between Paper A and Paper B.\n"
        + _OUTPUT_RULES
    )
    return _assemble(instruction, title_a, abstract_a, title_b, abstract_b)


def evidence_comparison_prompt(
    title_a: str, abstract_a: str, title_b: str, abstract_b: str
) -> str:
    """Ask for a structured comparison of the evidence, then the same JSON."""
    instruction = (
        "Compare Paper A and Paper B in this order before you decide: "
        "the scientific question they share, the result each paper reports, "
        "and what differs (measure, sample, method, or definition).\n"
        "The explanation must use that comparison.\n"
        + _OUTPUT_RULES
    )
    return _assemble(instruction, title_a, abstract_a, title_b, abstract_b)


def build_user_prompt(strategy: str, title_a: str, abstract_a: str, title_b: str, abstract_b: str) -> str:
    if strategy == "zero_shot":
        return zero_shot_prompt(title_a, abstract_a, title_b, abstract_b)
    if strategy == "evidence_comparison":
        return evidence_comparison_prompt(title_a, abstract_a, title_b, abstract_b)
    raise ValueError(f"Unknown strategy: {strategy}")


def _assemble(instruction: str, title_a: str, abstract_a: str, title_b: str, abstract_b: str) -> str:
    papers = _PAPER_BLOCK.format(
        title_a=title_a.strip(),
        abstract_a=abstract_a.strip(),
        title_b=title_b.strip(),
        abstract_b=abstract_b.strip(),
    )
    return f"{instruction}\n\n{papers}\n"
