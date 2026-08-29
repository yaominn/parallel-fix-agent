# Parallel Fix Agent

Give it a repo with failing tests. A central planner proposes **N genuinely different
fix strategies**; N agents implement them **simultaneously in isolated Daytona
sandboxes**; the test suite decides the winner. You get N candidate patches, ranked.

The point is search over solution space. One agent commits to one hypothesis and lives
with it. Here, N agents each commit to a different hypothesis and pytest arbitrates —
and because each runs in its own sandbox, candidate 3 rewriting a core module cannot
corrupt candidate 1.

```
   BASE SANDBOX ──► clone repo ──► install deps ──► pytest (baseline failures)
        │                                  ↑
        │                      done exactly ONCE
        ▼
   PLANNER (1 LLM call) ──► N distinct strategies
        │
        ▼
   SNAPSHOT the warm filesystem  ──►  N candidates, each already warm
        │
   ┌────┴────┬─────────┐
   ▼         ▼         ▼
 agent 1   agent 2   agent 3     loop: edit → pytest → read failure → fix
   │         │         │
   └────┬────┴─────────┘
        ▼
   RANK: passing first, then smallest diff
```

## Setup

```bash
# 1. Daytona key
echo 'DAYTONA_API_KEY=dtn_...' > .env

# 2. Model (local, free)
ollama pull ornith:9b-q8_0
OLLAMA_NUM_PARALLEL=3 ollama serve
```

Keep `-n` at or below `OLLAMA_NUM_PARALLEL`; inference is the bottleneck, and extra
candidates just queue behind it.

<details>
<summary>Using a hosted model instead</summary>

Every request goes through `parallel_fix/llm.py`, which speaks the OpenAI wire format,
so switching providers is environment variables rather than a code change:

```bash
# in .env
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o
```

Any OpenAI-compatible endpoint works the same way (OpenRouter, Together, vLLM).
</details>

## Run

```bash
.venv/bin/python run.py --seed-demo                 # bundled demo repo
.venv/bin/python run.py --repo https://github.com/user/proj   # any public repo
.venv/bin/python run.py --local ~/some/broken/repo  # a local directory
.venv/bin/python run.py --seed-demo -n 5            # 5 candidates

.venv/bin/python cleanup.py --list                  # leak check
```

Results land in `results/run-<timestamp>/` — one `.diff` per candidate plus a ranked
`summary.md`.

## Design notes

**Amortized fan-out.** Cloning and `pip install` happen once, on the base sandbox. That
filesystem is snapshotted (~27s) and each candidate starts from it (~4s), so adding
candidates is cheap. The naive "clone N times" design pays the dependency install N
times over — on a repo with a real `requirements.txt` that is the difference between a
demo that lands and one that times out.

> The SDK also exposes `sandbox.fork()` (copy-on-write, cheaper still), but it returns
> 422 *"Forking is not supported for this sandbox"* on this account — verified from both
> STARTED and STOPPED states, so it is a tier limit, not a retryable error. If your
> account has forking enabled, swapping `_fan_out()` to use it is a few lines.

**Strategy distinctness is enforced in the prompt, and verified in the report.** N
near-identical strategies produce N near-identical diffs, which makes the whole system an
expensive way to run one agent. The planner is pushed to diverge on substance — fix at the
call site vs. in the helper vs. at the data definition; repair the logic vs. replace it
with a stdlib approach.

Agents don't always obey. So the report counts **unique patches**, not candidates: each
diff is fingerprinted on its `+`/`-` content (ignoring blob hashes and line numbers), and
a candidate that reproduces an earlier patch is marked as a duplicate. A run that reports
`3/3 green | 1 unique patch` explored one solution, not three — and now says so.

**A baseline that never ran is not a bug to fix.** Only pytest exit 1 means real test
failures. Exit 2-5 mean the suite was interrupted, errored, or collected nothing — a
dependency or config problem — so the run stops and reports the cause instead of sending
agents to "repair" code that was never exercised.

**Built for a small local model.** Malformed tool-call arguments are handed back to the
model as the tool result so it can self-correct; pytest output is truncated before being
fed back so a long traceback cannot eat the context window across turns.

**Cleanup is belt-and-braces.** Every sandbox gets a TTL at creation *and* is deleted in
a `finally`, and the snapshot is removed too. A crashed run mid-demo should not leave
sandboxes burning credits. `cleanup.py` sweeps anything that still escapes.

## The bottleneck, stated honestly

Daytona candidates run genuinely in parallel, but all N agents queue against one local
Ollama, so **inference is the limit, not sandboxes**. Wall-clock is roughly
`N × turns × latency ÷ OLLAMA_NUM_PARALLEL`. Default `N=3` matches the slot count.

Everything LLM-facing goes through `parallel_fix/llm.py`, so moving to a hosted endpoint
to remove that ceiling is a config change:

```bash
LLM_BASE_URL=https://openrouter.ai/api/v1 LLM_API_KEY=sk-... \
LLM_MODEL=qwen/qwen3-coder .venv/bin/python run.py --seed-demo -n 6
```

## Layout

| Path | Role |
|---|---|
| `parallel_fix/config.py` | all tunables |
| `parallel_fix/llm.py` | OpenAI-compatible client, JSON + tool-call repair |
| `parallel_fix/planner.py` | one call → N distinct strategies |
| `parallel_fix/sandbox_tools.py` | agent tools bound to one sandbox |
| `parallel_fix/worker.py` | per-candidate agent loop |
| `parallel_fix/orchestrator.py` | base → plan → fan out → race → clean up |
| `demo_repo/` | seeded repo whose bug has several defensible fixes |
| `test_worker_loop.py` | worker loop test with a scripted LLM (no model needed) |
