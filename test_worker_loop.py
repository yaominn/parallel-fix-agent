"""Exercise the full worker loop against a REAL sandbox with a SCRIPTED LLM.

Validates tool dispatch, message shapes, pytest feedback and diff capture without
depending on model quality. Also asserts the malformed-tool-call repair path works,
since that is the most likely failure mode with a small local model.
"""
import json, os, time, types
from dotenv import load_dotenv
from daytona import Daytona, DaytonaConfig
from parallel_fix.config import CONFIG, REPO_DIR
from parallel_fix.orchestrator import _new_sandbox_params, _seed_demo_repo, _install_dependencies
from parallel_fix.worker import run_worker

def call(cid, name, args_str):
    return types.SimpleNamespace(id=cid, function=types.SimpleNamespace(name=name, arguments=args_str))

def msg(content="", tool_calls=None):
    return types.SimpleNamespace(content=content, tool_calls=tool_calls)

FIXED = '''from decimal import Decimal

DISCOUNT_TIERS = [
    (1, Decimal("0.00")),
    (10, Decimal("0.05")),
    (50, Decimal("0.10")),
    (100, Decimal("0.20")),
]


def tier_for(quantity):
    rate = Decimal("0.00")
    for min_qty, tier_rate in DISCOUNT_TIERS:
        if quantity >= min_qty:
            rate = tier_rate
    return rate


def line_total(unit_price, quantity):
    gross = Decimal(str(unit_price)) * quantity
    net = gross * (Decimal("1") - tier_for(quantity))
    return float(round(net, 2))


def cart_total(lines):
    return float(sum(Decimal(str(line_total(p, q))) for p, q in lines))
'''

class ScriptedLLM:
    """Turn 1: malformed JSON args (tests repair). Turn 2: real fix. Turn 3: pytest."""
    def __init__(self): self.turn = 0
    def chat(self, client, messages, tools=None, cfg=None):
        self.turn += 1
        if self.turn == 1:
            return msg("", [call("c1", "read_file", "{path: not json")])          # malformed
        if self.turn == 2:
            return msg("", [call("c2", "read_file", json.dumps({"path": "src/cartkit/pricing.py"}))])
        if self.turn == 3:
            return msg("", [call("c3", "write_file", json.dumps({"path": "src/cartkit/pricing.py", "content": FIXED}))])
        return msg("", [call("c4", "run_pytest", "{}")])

load_dotenv()
scripted = ScriptedLLM()
import parallel_fix.worker as W
W.chat = scripted.chat   # inject

daytona = Daytona(DaytonaConfig(api_key=os.environ["DAYTONA_API_KEY"]))
demo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_repo")
sb = None
try:
    sb = daytona.create(_new_sandbox_params(CONFIG, "looptest"), timeout=180)
    _seed_demo_repo(sb, demo); _install_dependencies(sb)
    sb.process.exec("git add -A && git -c user.email=b@l -c user.name=b commit -q -m base || true", cwd=REPO_DIR, timeout=300)
    print(f"sandbox ready {sb.id}\n")

    strategy = {"id": 1, "name": "inclusive tier comparison",
                "hypothesis": "tier_for uses > instead of >=",
                "approach": "flip the comparison", "files": ["src/cartkit/pricing.py"]}

    res = run_worker(None, sb, strategy, "2 failed, 5 passed", CONFIG, log=lambda m: print("   ", m))

    print(f"\nRESULT passed={res['passed']} turns={res['turns']} diff_lines={len(res['diff'].splitlines())}")
    assert res["passed"], "worker should have reached green"
    assert res["diff"], "diff should be non-empty"
    assert "min_qty" in res["diff"], "diff should touch the tier comparison"
    print("\n*** worker loop verified: malformed-args repair, edit, pytest-green, diff capture ***")
finally:
    if sb:
        try: sb.delete(); print("sandbox deleted")
        except Exception as e: print("cleanup warn:", e)
