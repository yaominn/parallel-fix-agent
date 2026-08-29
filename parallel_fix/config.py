"""Central configuration. Everything tunable lives here."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

# Load .env HERE, not in the entry point. CONFIG is built at import time, so a
# load_dotenv() call inside main() would run too late and every default would fall
# back as if .env were empty.
load_dotenv()

REPO_DIR = "/home/daytona/repo"


@dataclass
class Config:
    # --- LLM (OpenAI-compatible endpoint; local Ollama by default) ---
    # Every request goes through llm.py, which speaks the OpenAI wire format, so
    # moving to a hosted provider is environment variables rather than a code change:
    #   LLM_BASE_URL=https://api.openai.com/v1  LLM_API_KEY=sk-...  LLM_MODEL=gpt-4o
    base_url: str = field(
        default_factory=lambda: os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
    )
    api_key: str = field(
        default_factory=lambda: os.environ.get("LLM_API_KEY")
        or os.environ.get("OPENAI_API_KEY", "ollama")
    )
    model: str = field(default_factory=lambda: os.environ.get("LLM_MODEL", "ornith:9b"))
    temperature: float = 0.6  # some spread helps candidates diverge
    request_timeout: float = 600.0
    # write_file sends a WHOLE file back, so this has to fit the largest file an agent
    # may rewrite. 1536 was a guard against a small local model rambling; on a hosted
    # model that ceiling silently truncates patches instead.
    max_tokens: int = 4096

    # --- Fan-out ---
    candidates: int = 3  # match OLLAMA_NUM_PARALLEL; inference is the bottleneck
    max_turns: int = 8  # agent turns per worker before giving up

    # --- Sandboxes ---
    ttl_minutes: int = 45  # hard backstop so a crashed run cannot leak
    auto_stop_interval: int = 15
    label_app: str = "parallel-fix"

    # --- Output budgets (protect the context window) ---
    max_test_output: int = 4000
    max_file_bytes: int = 20000
    exec_timeout: int = 300


CONFIG = Config()
