"""The central planner: one LLM call that proposes N *distinct* fix strategies.

Distinctness is the whole point. N near-identical strategies produce N near-identical
diffs and the parallel search degenerates into an expensive way to run one agent, so
the prompt spends most of its budget forcing genuine divergence.
"""

from .llm import chat_json

STRATEGY_SCHEMA = {
    "type": "object",
    "properties": {
        "strategies": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Short label, 2-5 words."},
                    "hypothesis": {"type": "string", "description": "Why the tests fail."},
                    "approach": {"type": "string", "description": "Concrete steps to fix it."},
                    "files": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["name", "hypothesis", "approach", "files"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["strategies"],
    "additionalProperties": False,
}

SYSTEM = """You are the planning stage of an automated repair system.

You will be shown a repository whose tests fail. Your job is NOT to fix it. Your job is
to propose several genuinely DIFFERENT strategies that separate engineers might each
defend in code review. Independent agents will implement each one in isolation, and the
test suite decides the winner.

The strategies must diverge in substance, not wording. Good axes of divergence:
  - fix at the call site vs. inside the helper vs. at the data definition
  - repair the existing logic vs. replace it with a standard-library approach
  - change behaviour vs. change the representation the logic operates on

Two strategies that edit the same line the same way are a wasted slot. If the bug is
genuinely narrow, still differentiate by technique and blast radius.

Never propose editing the test files: the tests define correctness here."""

USER_TEMPLATE = """Repository files:
{files}

Failing test output:
{test_output}

Relevant source:
{sources}

Propose exactly {n} distinct strategies to make the tests pass.
Return JSON: {{"strategies": [{{"name", "hypothesis", "approach", "files"}}]}}"""


def plan(client, *, files, test_output, sources, n, cfg=None):
    """Return a list of exactly `n` strategy dicts."""
    kwargs = {"cfg": cfg} if cfg else {}
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": USER_TEMPLATE.format(
                files=files, test_output=test_output, sources=sources, n=n
            ),
        },
    ]

    data = chat_json(client, messages, STRATEGY_SCHEMA, **kwargs)
    strategies = data.get("strategies") or []

    if not strategies:
        raise RuntimeError("Planner returned no strategies.")

    # Pad or trim to exactly n. A small model may miscount; recycling a strategy is
    # better than crashing the run, and the duplicate is visible in the report.
    while len(strategies) < n:
        strategies.append(dict(strategies[len(strategies) % len(strategies)]))
    strategies = strategies[:n]

    for i, strategy in enumerate(strategies, 1):
        strategy["id"] = i
        strategy.setdefault("name", f"strategy-{i}")
        strategy.setdefault("files", [])
    return strategies
