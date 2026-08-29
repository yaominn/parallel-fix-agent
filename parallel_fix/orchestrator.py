"""Pipeline: build one base sandbox, plan N strategies, fan out N candidates, race them.

The fan-out is the core idea: clone the repo and install dependencies exactly ONCE,
capture that warm filesystem, then bring up N candidates from it. Each candidate starts
with deps already installed, so fan-out costs seconds instead of repeating the install
N times.

Mechanism note: the SDK exposes `sandbox.fork()` (copy-on-write) which would be the
cheapest path, but it returns 422 "Forking is not supported for this sandbox" on this
account — verified from both STARTED and STOPPED states, so it is a tier/infrastructure
limit rather than something retrying fixes. Snapshots give the same amortization
(~27s to capture, ~4s per candidate) and are used instead.
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor

from daytona import CreateSandboxFromSnapshotParams, Daytona, DaytonaConfig

from .config import CONFIG, REPO_DIR
from .llm import make_client
from .planner import plan
from .sandbox_tools import _clip
from .worker import run_worker


def _log(message):
    print(f"[{time.strftime('%H:%M:%S')}] {message}", flush=True)


def _new_sandbox_params(cfg, role, snapshot=None):
    kwargs = {
        "labels": {"app": cfg.label_app, "role": role},
        "ttl_minutes": cfg.ttl_minutes,  # backstop: a crashed run cannot leak forever
        "auto_stop_interval": cfg.auto_stop_interval,
    }
    if snapshot:
        kwargs["snapshot"] = snapshot
    else:
        kwargs["language"] = "python"
    return CreateSandboxFromSnapshotParams(**kwargs)


def _seed_demo_repo(sandbox, local_dir):
    """Upload the bundled demo repo and make it a git repo."""
    for root, _dirs, files in os.walk(local_dir):
        if any(part in root for part in (".git", "__pycache__", ".egg-info")):
            continue
        for filename in files:
            if filename.endswith(".pyc"):
                continue
            local_path = os.path.join(root, filename)
            relative = os.path.relpath(local_path, local_dir)
            with open(local_path, "rb") as handle:
                sandbox.fs.upload_file(handle.read(), f"{REPO_DIR}/{relative}")
    sandbox.process.exec("git init -q .", cwd=REPO_DIR, timeout=120)


def _install_dependencies(sandbox):
    script = """
set -e
python -m pip install -q --upgrade pip >/dev/null 2>&1 || true
if [ -f requirements.txt ]; then python -m pip install -q -r requirements.txt || true; fi
if [ -f pyproject.toml ] || [ -f setup.py ]; then python -m pip install -q -e . || true; fi
python -m pip install -q pytest || true
echo "dependencies ready"
"""
    return sandbox.process.exec(script, cwd=REPO_DIR, timeout=900)


def _collect_context(sandbox, cfg):
    """Repo file list plus non-test sources, for the planner."""
    files = sandbox.process.exec("git ls-files", cwd=REPO_DIR, timeout=120).result or ""

    source_paths = [
        line.strip()
        for line in files.splitlines()
        if line.strip().endswith(".py") and "test" not in line.lower()
    ]

    chunks = []
    budget = cfg.max_file_bytes * 2
    for path in source_paths:
        body = sandbox.process.exec(f"cat '{path}'", cwd=REPO_DIR, timeout=120).result or ""
        chunk = f"--- {path} ---\n{body}"
        if budget - len(chunk) < 0:
            break
        budget -= len(chunk)
        chunks.append(chunk)

    return files, "\n\n".join(chunks)


def _fan_out(daytona, base, snapshot_name, count, cfg):
    """Capture the warm base once, then bring up `count` candidates from it."""
    started = time.time()
    base.create_snapshot(snapshot_name, timeout=900)
    _log(f"captured warm snapshot in {time.time() - started:.1f}s")

    started = time.time()
    with ThreadPoolExecutor(max_workers=count) as pool:
        candidates = list(
            pool.map(
                lambda _: daytona.create(
                    _new_sandbox_params(cfg, "candidate", snapshot=snapshot_name), timeout=300
                ),
                range(count),
            )
        )
    _log(f"brought up {len(candidates)} warm candidates in {time.time() - started:.1f}s")
    return candidates


def run_pipeline(*, repo_url=None, demo_dir=None, cfg=CONFIG, api_key=None):
    """Full run. Always tears down every sandbox and snapshot it created."""
    if not (repo_url or demo_dir):
        raise ValueError("Provide either repo_url or demo_dir.")

    daytona = Daytona(DaytonaConfig(api_key=api_key or os.environ["DAYTONA_API_KEY"]))
    client = make_client(cfg)

    base = None
    candidates = []
    snapshot_name = f"pfix-{int(time.time())}"
    started = time.time()

    try:
        # 1. Base sandbox -------------------------------------------------
        _log("creating base sandbox")
        base = daytona.create(_new_sandbox_params(cfg, "base"), timeout=180)
        _log(f"base sandbox {base.id}")

        if repo_url:
            _log(f"cloning {repo_url}")
            base.git.clone(repo_url, REPO_DIR, depth=1)
        else:
            _log("seeding demo repo")
            _seed_demo_repo(base, demo_dir)

        _log("installing dependencies (once — candidates inherit this)")
        _install_dependencies(base)

        # Commit the pristine state so each candidate's `git diff` is exactly its fix.
        base.process.exec(
            "git add -A && git -c user.email=bot@local -c user.name=bot commit -q -m baseline || true",
            cwd=REPO_DIR,
            timeout=300,
        )

        # 2. Baseline failures --------------------------------------------
        baseline = base.process.exec(
            "python -m pytest -q --tb=short 2>&1", cwd=REPO_DIR, timeout=cfg.exec_timeout
        )
        if baseline.exit_code == 0:
            _log("tests already pass — nothing to fix")
            return {"strategies": [], "results": [], "baseline_passed": True}
        if baseline.exit_code != 1:
            # pytest exit codes: 1 = tests failed (what we can repair). 2 = interrupted,
            # 3 = internal error, 4 = bad usage, 5 = nothing collected. Those all mean the
            # suite never actually ran — a dependency or config problem, not a bug to fix.
            # Sending agents at it would have them "repair" code that was never exercised.
            _log(f"pytest exited {baseline.exit_code} — the suite did not run; not a repairable failure")
            return {
                "strategies": [],
                "results": [],
                "baseline_passed": False,
                "baseline_error": {
                    "exit_code": baseline.exit_code,
                    "output": _clip(baseline.result, cfg.max_test_output),
                },
            }
        baseline_output = _clip(baseline.result, cfg.max_test_output)
        _log(f"baseline failing (exit {baseline.exit_code})")

        # 3. Plan ----------------------------------------------------------
        files, sources = _collect_context(base, cfg)
        _log(f"planning {cfg.candidates} strategies")
        strategies = plan(
            client,
            files=files,
            test_output=baseline_output,
            sources=sources,
            n=cfg.candidates,
            cfg=cfg,
        )
        for strategy in strategies:
            _log(f"  {strategy['id']}. {strategy['name']}")

        # 4. Fan out --------------------------------------------------------
        candidates = _fan_out(daytona, base, snapshot_name, len(strategies), cfg)

        # 5. Race ------------------------------------------------------------
        _log("running candidates in parallel")
        with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
            futures = [
                pool.submit(run_worker, client, sandbox, strategy, baseline_output, cfg, _log)
                for sandbox, strategy in zip(candidates, strategies)
            ]
            results = []
            for future in futures:
                try:
                    results.append(future.result())
                except Exception as exc:
                    _log(f"candidate crashed: {exc}")

        results.sort(key=lambda r: (not r["passed"], len(r["diff"])))
        _log(
            f"done in {time.time() - started:.0f}s — "
            f"{sum(r['passed'] for r in results)}/{len(results)} passing"
        )
        return {"strategies": strategies, "results": results, "baseline_passed": False}

    finally:
        # Always tear down, even on crash or Ctrl-C.
        for sandbox in candidates + ([base] if base else []):
            try:
                sandbox.delete()
            except Exception as exc:
                _log(f"WARNING: could not delete {getattr(sandbox, 'id', '?')}: {exc}")
        try:
            daytona.snapshot.delete(daytona.snapshot.get(snapshot_name))
        except Exception:
            pass  # never created, or already gone
        _log("all sandboxes and the snapshot deleted")
