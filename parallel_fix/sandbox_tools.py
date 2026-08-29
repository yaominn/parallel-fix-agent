"""Agent tools, each bound to one specific sandbox.

A ToolBox instance owns exactly one sandbox, so a worker physically cannot touch
another candidate's filesystem — the isolation guarantee is structural, not a
convention the model has to respect.
"""

import json

from .config import CONFIG, REPO_DIR


def _clip(text: str, limit: int) -> str:
    if text is None:
        return ""
    if len(text) <= limit:
        return text
    half = limit // 2
    omitted = len(text) - limit
    return f"{text[:half]}\n\n... [{omitted} chars omitted] ...\n\n{text[-half:]}"


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List the files tracked in the repository.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file. Path is relative to the repository root.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "e.g. src/pkg/mod.py"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Overwrite a file with new content. Always read it first.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string", "description": "Complete new file contents."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_pytest",
            "description": "Run the test suite and return the result.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_bash",
            "description": "Run a shell command in the repository root.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
]


class ToolBox:
    """Dispatches tool calls into one sandbox."""

    def __init__(self, sandbox, cfg=CONFIG, repo_dir=REPO_DIR):
        self.sandbox = sandbox
        self.cfg = cfg
        self.repo_dir = repo_dir
        self.tests_passed = False  # set by run_pytest; the worker's stop signal

    # --- individual tools -------------------------------------------------

    def list_files(self):
        result = self.sandbox.process.exec(
            "git ls-files", cwd=self.repo_dir, timeout=self.cfg.exec_timeout
        )
        return _clip(result.result, self.cfg.max_file_bytes)

    def read_file(self, path):
        result = self.sandbox.process.exec(
            f"cat {json.dumps(path)}", cwd=self.repo_dir, timeout=self.cfg.exec_timeout
        )
        if result.exit_code != 0:
            return f"ERROR: could not read {path}: {result.result}"
        return _clip(result.result, self.cfg.max_file_bytes)

    def write_file(self, path, content):
        full = f"{self.repo_dir}/{path.lstrip('/')}"
        try:
            self.sandbox.fs.upload_file(content.encode(), full)
        except Exception as exc:
            return f"ERROR: could not write {path}: {exc}"
        return f"Wrote {len(content)} bytes to {path}."

    def run_pytest(self):
        result = self.sandbox.process.exec(
            "python -m pytest -q --tb=short 2>&1",
            cwd=self.repo_dir,
            timeout=self.cfg.exec_timeout,
        )
        self.tests_passed = result.exit_code == 0
        status = "ALL TESTS PASSED" if self.tests_passed else "TESTS STILL FAILING"
        return f"{status} (exit {result.exit_code})\n\n{_clip(result.result, self.cfg.max_test_output)}"

    def run_bash(self, command):
        result = self.sandbox.process.exec(
            command, cwd=self.repo_dir, timeout=self.cfg.exec_timeout
        )
        return f"exit {result.exit_code}\n{_clip(result.result, self.cfg.max_test_output)}"

    # --- dispatch ---------------------------------------------------------

    def dispatch(self, name, arguments):
        """Run a tool by name. Returns a string; never raises."""
        handler = {
            "list_files": self.list_files,
            "read_file": self.read_file,
            "write_file": self.write_file,
            "run_pytest": self.run_pytest,
            "run_bash": self.run_bash,
        }.get(name)

        if handler is None:
            return f"ERROR: unknown tool {name!r}. Available: list_files, read_file, write_file, run_pytest, run_bash."

        try:
            return handler(**arguments)
        except TypeError as exc:
            return f"ERROR: wrong arguments for {name}: {exc}"
        except Exception as exc:
            return f"ERROR: {name} failed: {exc}"

    # --- results ----------------------------------------------------------

    def diff(self):
        result = self.sandbox.process.exec(
            "git diff", cwd=self.repo_dir, timeout=self.cfg.exec_timeout
        )
        return result.result or ""
