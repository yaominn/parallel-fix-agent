#!/usr/bin/env python
"""Leak safety net: list or delete sandboxes left behind by a crashed run."""

import argparse
import os
import sys

from daytona import Daytona, DaytonaConfig
from dotenv import load_dotenv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show sandboxes (default)")
    parser.add_argument("--delete-all", action="store_true", help="delete every sandbox")
    args = parser.parse_args()

    load_dotenv()
    if not os.environ.get("DAYTONA_API_KEY"):
        sys.exit("DAYTONA_API_KEY not set — add it to .env")

    daytona = Daytona(DaytonaConfig(api_key=os.environ["DAYTONA_API_KEY"]))
    sandboxes = list(daytona.list())

    if not sandboxes:
        print("No sandboxes. Nothing is costing you anything.")
        return

    print(f"{len(sandboxes)} sandbox(es):")
    for sandbox in sandboxes:
        labels = getattr(sandbox, "labels", {}) or {}
        print(f"  {sandbox.id}  {sandbox.state}  labels={labels}")

    if args.delete_all:
        # Destructive, so it only ever runs behind the explicit flag.
        for sandbox in sandboxes:
            try:
                sandbox.delete()
                print(f"  deleted {sandbox.id}")
            except Exception as exc:
                print(f"  FAILED to delete {sandbox.id}: {exc}")
    else:
        print("\nRun with --delete-all to remove them.")


if __name__ == "__main__":
    main()
