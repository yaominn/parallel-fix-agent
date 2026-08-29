#!/usr/bin/env python
"""Parallel Fix Agent — N candidate repairs, raced in isolated Daytona sandboxes."""

import argparse
import os
import sys

from dotenv import load_dotenv

from parallel_fix.config import CONFIG
from parallel_fix.orchestrator import run_pipeline
from parallel_fix.report import print_summary, write_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--repo", help="GitHub URL of a repo with failing tests")
    source.add_argument("--seed-demo", action="store_true", help="use the bundled demo repo")
    source.add_argument("--local", help="path to a local directory holding a repo with failing tests")
    parser.add_argument("-n", "--candidates", type=int, default=CONFIG.candidates)
    parser.add_argument("--max-turns", type=int, default=CONFIG.max_turns)
    parser.add_argument("--model", default=CONFIG.model)
    args = parser.parse_args()

    load_dotenv()  # config.py already did this; harmless, and keeps the entry point honest
    if not os.environ.get("DAYTONA_API_KEY"):
        sys.exit("DAYTONA_API_KEY not set — add it to .env")

    CONFIG.candidates = args.candidates
    CONFIG.max_turns = args.max_turns
    CONFIG.model = args.model

    # Fail before creating a sandbox rather than after the planner call fails.
    if not CONFIG.api_key:
        sys.exit(
            "No LLM API key — add OPENAI_API_KEY to .env.\n"
            "For a local Ollama instead, set LLM_BASE_URL/LLM_API_KEY/LLM_MODEL."
        )

    if args.local:
        local_dir = os.path.abspath(os.path.expanduser(args.local))
        if not os.path.isdir(local_dir):
            sys.exit(f"--local: not a directory: {local_dir}")
    else:
        local_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_repo")

    outcome = run_pipeline(
        repo_url=args.repo,
        demo_dir=None if args.repo else local_dir,
        cfg=CONFIG,
    )

    if outcome.get("baseline_passed"):
        print("The repository's tests already pass — nothing to fix.")
        return

    error = outcome.get("baseline_error")
    if error:
        meaning = {
            2: "the test run was interrupted",
            3: "pytest hit an internal error",
            4: "pytest was invoked incorrectly",
            5: "no tests were collected",
        }.get(error["exit_code"], "the test run did not complete")
        print(
            f"\nThe test suite never ran (pytest exit {error['exit_code']} — {meaning}).\n"
            "That is a dependency or configuration problem in the repository, not a bug\n"
            "to repair, so no candidates were launched. Last output:\n"
        )
        print(error["output"])
        return

    run_dir = write_report(outcome)
    print_summary(outcome, run_dir)


if __name__ == "__main__":
    main()
