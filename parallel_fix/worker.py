"""One worker = one strategy, one forked sandbox, one agent loop.

Loop: think -> edit -> run pytest -> read the failure -> edit again, until the suite is
green or the turn budget runs out. Feeding real pytest output back each turn is what
separates this from one-shot patching.
"""

import json

from .config import CONFIG
from .llm import chat
from .sandbox_tools import TOOL_SCHEMAS, ToolBox

SYSTEM = """You are fixing a Python repository so its test suite passes.

You have been assigned ONE specific strategy. Follow it, even if you can see another
route — a sibling agent is already exploring that one. Deviating collapses the search.

Rules:
  - Never edit files under tests/. The tests define correctness.
  - Read a file before you overwrite it; write_file replaces the whole file.
  - After every edit, call run_pytest to check your work.
  - Keep going until run_pytest reports ALL TESTS PASSED, then stop.

Work through tool calls, not prose."""

USER_TEMPLATE = """Strategy: {name}

Hypothesis: {hypothesis}

Approach: {approach}

Likely files: {files}

Current failures:
{test_output}

Begin. Read the relevant source first, then make your edit."""


def run_worker(client, sandbox, strategy, baseline_output, cfg=CONFIG, log=None):
    """Drive one candidate to completion. Returns a result dict."""

    def emit(message):
        if log:
            log(f"[candidate {strategy['id']}] {message}")

    tools = ToolBox(sandbox, cfg=cfg)
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": USER_TEMPLATE.format(
                name=strategy.get("name", ""),
                hypothesis=strategy.get("hypothesis", ""),
                approach=strategy.get("approach", ""),
                files=", ".join(strategy.get("files") or []) or "(not specified)",
                test_output=baseline_output,
            ),
        },
    ]

    turns_used = 0
    idle_turns = 0  # consecutive turns with no tool call

    for turn in range(cfg.max_turns):
        turns_used = turn + 1
        try:
            reply = chat(client, messages, tools=TOOL_SCHEMAS, cfg=cfg)
        except Exception as exc:
            emit(f"LLM error, aborting: {exc}")
            break

        tool_calls = getattr(reply, "tool_calls", None) or []

        # Record the assistant turn in the exact shape the API expects back.
        messages.append(
            {
                "role": "assistant",
                "content": reply.content or "",
                **(
                    {
                        "tool_calls": [
                            {
                                "id": call.id,
                                "type": "function",
                                "function": {
                                    "name": call.function.name,
                                    "arguments": call.function.arguments,
                                },
                            }
                            for call in tool_calls
                        ]
                    }
                    if tool_calls
                    else {}
                ),
            }
        )

        if not tool_calls:
            idle_turns += 1
            emit(f"turn {turns_used}: no tool call")
            if idle_turns >= 2:
                emit("model stopped calling tools; ending")
                break
            messages.append(
                {
                    "role": "user",
                    "content": "You did not call a tool. Use read_file / write_file / run_pytest to make progress.",
                }
            )
            continue

        idle_turns = 0
        for call in tool_calls:
            name = call.function.name
            # Malformed argument JSON is the classic small-model failure. Hand the
            # parse error back as the tool result so the model can self-correct.
            try:
                arguments = json.loads(call.function.arguments or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError("arguments must be a JSON object")
            except Exception as exc:
                result = f"ERROR: could not parse arguments for {name}: {exc}. Send valid JSON."
            else:
                result = tools.dispatch(name, arguments)

            emit(f"turn {turns_used}: {name} -> {result.splitlines()[0][:90] if result else ''}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

        if tools.tests_passed:
            emit("tests passing")
            break

    # Trust a fresh run over loop state, in case the last action was an edit.
    final = tools.run_pytest()
    passed = tools.tests_passed

    return {
        "id": strategy["id"],
        "strategy": strategy,
        "passed": passed,
        "turns": turns_used,
        "diff": tools.diff(),
        "final_output": final,
    }
