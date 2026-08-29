"""Central configuration. Everything tunable lives here."""

import os
from dataclasses import dataclass, field

REPO_DIR = "/home/daytona/repo"


@dataclass
class Config:
    # --- LLM (OpenAI-compatible; Ollama by default) ---
    # Swap base_url + model to move to a hosted endpoint (OpenRouter, Together, ...)
    # without touching any other module.
    base_url: str = field(
        default_factory=lambda: os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
    )
    api_key: str = field(default_factory=lambda: os.environ.get("LLM_API_KEY", "ollama"))
    model: str = field(default_factory=lambda: os.environ.get("LLM_MODEL", "ornith:9b"))
    temperature: float = 0.6  # some spread helps candidates diverge
    request_timeout: float = 600.0
    max_tokens: int = 1536  # cap runaway generation on a small model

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
