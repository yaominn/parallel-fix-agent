"""Daytona smoke test: create a sandbox, run code + a shell command, then clean up."""

import os
from dotenv import load_dotenv
from daytona import Daytona, DaytonaConfig

load_dotenv()

api_key = os.environ.get("DAYTONA_API_KEY")
if not api_key:
    raise SystemExit("DAYTONA_API_KEY not set — put it in daytona-hackathon/.env")

daytona = Daytona(DaytonaConfig(api_key=api_key))

print("Creating sandbox...")
sandbox = daytona.create()
print(f"  id: {sandbox.id}")
print(f"  state: {sandbox.state}")

try:
    print("\nRunning Python in the sandbox...")
    resp = sandbox.process.code_run(
        'import sys, platform\n'
        'print("hello from the sandbox")\n'
        'print("python:", sys.version.split()[0])\n'
        'print("machine:", platform.machine())\n'
        'print("sum:", sum(range(101)))'
    )
    print(f"  exit code: {resp.exit_code}")
    print("  --- output ---")
    print("  " + "\n  ".join(resp.result.strip().splitlines()))

    print("\nRunning a shell command...")
    sh = sandbox.process.exec("whoami && pwd && nproc && free -h | head -2")
    print(f"  exit code: {sh.exit_code}")
    print("  " + "\n  ".join(sh.result.strip().splitlines()))

    print("\nFile system round-trip...")
    sandbox.fs.upload_file(b"hackathon payload\n", "/home/daytona/hello.txt")
    print("  read back:", sandbox.fs.download_file("/home/daytona/hello.txt").decode().strip())

finally:
    print("\nDeleting sandbox...")
    sandbox.delete()
    print("  done.")
