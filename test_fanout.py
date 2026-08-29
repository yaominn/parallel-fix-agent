"""Find a working warm fan-out mechanism: fork vs snapshot."""
import os, time
from dotenv import load_dotenv
from daytona import Daytona, DaytonaConfig, CreateSandboxFromSnapshotParams
from parallel_fix.config import CONFIG, REPO_DIR
from parallel_fix.orchestrator import _new_sandbox_params, _seed_demo_repo, _install_dependencies

load_dotenv()
daytona = Daytona(DaytonaConfig(api_key=os.environ["DAYTONA_API_KEY"]))
demo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_repo")
made = []

try:
    t=time.time()
    base = daytona.create(_new_sandbox_params(CONFIG, "base"), timeout=180); made.append(base)
    print(f"base {base.id} state={base.state} created {time.time()-t:.1f}s")
    _seed_demo_repo(base, demo)
    _install_dependencies(base)
    print("seeded + installed")

    print("\n--- attempt 1: fork while STARTED ---")
    try:
        f = base.fork(name=f"f-{int(time.time())}", timeout=180); made.append(f)
        print("  FORK OK", f.id)
    except Exception as e:
        print("  fork failed:", str(e)[:120])

    print("\n--- attempt 2: fork while STOPPED ---")
    try:
        base.stop(); base.wait_for_sandbox_stop()
        print("  stopped, state=", base.state)
        f = base.fork(name=f"fs-{int(time.time())}", timeout=180); made.append(f)
        print("  FORK OK", f.id)
    except Exception as e:
        print("  fork failed:", str(e)[:120])
    finally:
        try:
            base.start(); base.wait_for_sandbox_start()
        except Exception as e: print("  restart warn:", str(e)[:80])

    print("\n--- attempt 3: snapshot -> N sandboxes ---")
    snap = f"pfix-{int(time.time())}"
    t=time.time()
    base.create_snapshot(snap, timeout=600)
    print(f"  snapshot '{snap}' created in {time.time()-t:.1f}s")
    t=time.time()
    kids = []
    for i in range(2):
        k = daytona.create(CreateSandboxFromSnapshotParams(
            snapshot=snap, labels={"app": CONFIG.label_app, "role": "cand"},
            ttl_minutes=CONFIG.ttl_minutes), timeout=300)
        kids.append(k); made.append(k)
    print(f"  *** created 2 warm sandboxes from snapshot in {time.time()-t:.1f}s ***")
    for k in kids:
        r = k.process.exec("python -m pytest -q --tb=no 2>&1 | tail -2", cwd=REPO_DIR, timeout=300)
        print(f"  {k.id[:8]} warm-check exit={r.exit_code}: {r.result.strip().splitlines()[-1][:60]}")
finally:
    for s in made:
        try: s.delete()
        except Exception as e: print("cleanup warn:", str(e)[:80])
    print("\ncleaned up")
