"""Render a run's results to disk and to the terminal.

Reporting counts UNIQUE patches, not candidates. Agents frequently converge on the same
fix despite being handed different strategies, and a bare "3/3 passing" hides that — it
reads as three solutions when it may be one solution wearing three hats.
"""

import hashlib
import os
import time

SKIP_PREFIXES = ("diff --git", "index ", "--- ", "+++ ", "@@")


def diff_fingerprint(diff):
    """Hash only the added/removed content of a diff.

    Ignores hunk headers, blob hashes and line numbers, so two patches that make the
    same change match even if surrounding context shifted them around.
    """
    if not diff or not diff.strip():
        return "empty"
    changed = [
        line.rstrip()
        for line in diff.splitlines()
        if line.startswith(("+", "-")) and not line.startswith(SKIP_PREFIXES)
    ]
    if not changed:
        return "empty"
    return hashlib.sha256("\n".join(changed).encode()).hexdigest()[:12]


def annotate(results):
    """Tag each result with its fingerprint and which candidate first produced it."""
    first_seen = {}
    for result in results:
        fingerprint = diff_fingerprint(result.get("diff"))
        result["fingerprint"] = fingerprint
        if fingerprint in first_seen:
            result["duplicate_of"] = first_seen[fingerprint]
        else:
            first_seen[fingerprint] = result["id"]
            result["duplicate_of"] = None
    return results


def unique_count(results):
    """Distinct non-empty patches produced."""
    return len({r["fingerprint"] for r in results if r["fingerprint"] != "empty"})


def write_report(outcome, results_root="results"):
    """Write per-candidate diffs plus a ranked summary. Returns the run directory."""
    run_dir = os.path.join(results_root, f"run-{time.strftime('%Y%m%d-%H%M%S')}")
    os.makedirs(run_dir, exist_ok=True)

    results = annotate(outcome["results"])
    passing = sum(r["passed"] for r in results)
    unique = unique_count(results)

    lines = [
        "# Parallel fix run",
        "",
        f"- **Candidates:** {len(results)}",
        f"- **Suites green:** {passing}/{len(results)}",
        f"- **Unique patches:** {unique}",
        "",
    ]

    if unique < len([r for r in results if r["fingerprint"] != "empty"]):
        lines += [
            "> **The candidates converged.** Some agents produced byte-identical patches "
            "despite being assigned different strategies, so this run explored less ground "
            "than the candidate count suggests.",
            "",
        ]

    for result in results:
        strategy = result["strategy"]
        mark = "PASS" if result["passed"] else "FAIL"
        name = strategy.get("name", f"candidate {result['id']}")

        diff_name = f"candidate-{result['id']}.diff"
        with open(os.path.join(run_dir, diff_name), "w") as handle:
            handle.write(result["diff"] or "(no changes)\n")

        lines += [
            f"## [{mark}] {result['id']}. {name}",
            "",
            f"- **Hypothesis:** {strategy.get('hypothesis', '')}",
            f"- **Approach:** {strategy.get('approach', '')}",
            f"- **Turns used:** {result['turns']}",
            f"- **Patch fingerprint:** `{result['fingerprint']}`",
        ]
        if result["duplicate_of"]:
            lines.append(
                f"- **Duplicate:** identical to candidate {result['duplicate_of']} — "
                "this agent did not follow its assigned strategy."
            )
        lines += [
            f"- **Diff size:** {len((result['diff'] or '').splitlines())} lines → `{diff_name}`",
            "",
        ]
        if result["diff"]:
            lines += ["```diff", result["diff"].strip(), "```", ""]

    with open(os.path.join(run_dir, "summary.md"), "w") as handle:
        handle.write("\n".join(lines))

    return run_dir


def print_summary(outcome, run_dir):
    results = outcome["results"]  # already annotated by write_report
    passing = sum(r["passed"] for r in results)
    unique = unique_count(results)

    print("\n" + "=" * 70)
    print(f"  {passing}/{len(results)} suites green   |   {unique} unique patch(es)")
    print("=" * 70)

    for result in results:
        mark = "PASS" if result["passed"] else "FAIL"
        diff_lines = len((result["diff"] or "").splitlines())
        dupe = f"  == dup of #{result['duplicate_of']}" if result.get("duplicate_of") else ""
        print(
            f"  [{mark}] {result['id']}. {result['strategy'].get('name', '')[:38]:<38} "
            f"{diff_lines:>3} lines  {result['fingerprint']}{dupe}"
        )

    if unique < len([r for r in results if r["fingerprint"] != "empty"]):
        print(
            "\n  NOTE: agents converged — fewer distinct solutions than candidates.\n"
            "        Raising -n will mostly buy duplicate work until adherence improves."
        )
    print(f"\n  Full report: {run_dir}/summary.md\n")
