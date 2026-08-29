"""Thin OpenAI-compatible LLM wrapper.

Points at Ollama by default. Because everything goes through this module, moving to a
hosted endpoint is a base_url + model change in config.py, not a rewrite.

Small local models are markedly less reliable than frontier models at emitting
well-formed tool calls and JSON, so the helpers here repair and retry rather than
assuming the first response parses.
"""

import json
import time

from openai import OpenAI

from .config import CONFIG


def make_client(cfg=CONFIG) -> OpenAI:
    return OpenAI(base_url=cfg.base_url, api_key=cfg.api_key, timeout=cfg.request_timeout)


def chat(client, messages, tools=None, cfg=CONFIG, retries=3):
    """One chat completion. Retries transport errors with backoff."""
    kwargs = {
        "model": cfg.model,
        "messages": messages,
        "temperature": cfg.temperature,
        "max_tokens": cfg.max_tokens,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    last_error = None
    for attempt in range(retries):
        try:
            return client.chat.completions.create(**kwargs).choices[0].message
        except Exception as exc:  # transport, 5xx, model still loading
            last_error = exc
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"LLM call failed after {retries} attempts: {last_error}")


def chat_json(client, messages, schema, cfg=CONFIG, retries=2):
    """Chat constrained to a JSON schema, with a repair pass.

    Tries native json_schema support first; falls back to plain JSON mode, since
    OpenAI-compat coverage varies across local servers and versions.
    """
    attempts = [
        {"type": "json_schema", "json_schema": {"name": "response", "schema": schema, "strict": True}},
        {"type": "json_object"},
        None,
    ]

    convo = list(messages)
    last_error = None

    for response_format in attempts:
        for _ in range(retries):
            kwargs = {
                "model": cfg.model,
                "messages": convo,
                "temperature": cfg.temperature,
                "max_tokens": cfg.max_tokens,
            }
            if response_format:
                kwargs["response_format"] = response_format

            try:
                raw = client.chat.completions.create(**kwargs).choices[0].message.content or ""
            except Exception as exc:
                last_error = exc
                break  # this response_format is unsupported; try the next one

            try:
                return json.loads(_strip_fences(raw))
            except json.JSONDecodeError as exc:
                # Show the model its own broken output and ask for a repair.
                last_error = exc
                convo = list(messages) + [
                    {"role": "assistant", "content": raw[:2000]},
                    {
                        "role": "user",
                        "content": (
                            f"That was not valid JSON ({exc}). Reply with the raw JSON "
                            "object only — no prose, no markdown fences."
                        ),
                    },
                ]

    raise RuntimeError(f"Could not obtain valid JSON from the model: {last_error}")


def _strip_fences(text: str) -> str:
    """Local models often wrap JSON in markdown fences despite instructions."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:]  # drop ```json
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    # Salvage the outermost JSON value if the model added commentary around it.
    for opener, closer in (("{", "}"), ("[", "]")):
        start, end = text.find(opener), text.rfind(closer)
        if start != -1 and end > start:
            return text[start : end + 1]
    return text
