"""OpenAI-compatible chat client (Groq free tier by default; any compatible endpoint via .env).

Ported from whatsapp-ai-agent-ar/app/llm.py and extended with an on-disk response
cache so long benchmark runs can resume after a rate limit without re-spending tokens.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path = ROOT / ".env") -> None:
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.strip().partition("=")
            if sep and k and not k.startswith("#") and v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


class LLMError(RuntimeError):
    """Infrastructure failure (network, quota). The run is recorded as an error and retried on resume."""


class MalformedToolCall(RuntimeError):
    """The model emitted a tool call the provider could not parse (Groq 400 tool_use_failed).
    This is an agent failure, not an infrastructure error."""


def _key() -> str:
    return os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY") or ""


def _base() -> str:
    return os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")


def _cache_dir() -> Path:
    p = Path(os.getenv("KHIDMA_CACHE", ROOT / ".cache"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def chat(model: str, messages: list[dict], tools: list[dict] | None = None,
         temperature: float = 0.0, seed_tag: str = "", timeout: float = 90) -> dict:
    """One chat completion. Returns the raw assistant message dict plus 'usage'.

    seed_tag separates otherwise identical requests (e.g. trial index) in the cache.
    """
    body: dict = {"model": model, "temperature": temperature, "messages": messages}
    if tools:
        body["tools"] = tools
    key = hashlib.sha256(json.dumps([_base(), body, seed_tag], ensure_ascii=False,
                                    sort_keys=True).encode()).hexdigest()
    cfile = _cache_dir() / f"{key}.json"
    if cfile.exists():
        return json.loads(cfile.read_text(encoding="utf-8"))
    retries = int(os.getenv("LLM_RETRIES", "8"))
    r = None
    for attempt in range(retries + 1):
        try:
            r = httpx.post(f"{_base()}/chat/completions", json=body, timeout=timeout,
                           headers={"Authorization": f"Bearer {_key()}"})
        except httpx.HTTPError as e:
            if attempt == retries:
                raise LLMError(f"network: {e!r}") from e
            time.sleep(2 ** min(attempt, 5))
            continue
        if r.status_code in (429, 500, 502, 503) and attempt < retries:
            try:
                wait = float(r.headers.get("retry-after") or 2 ** min(attempt, 6))
            except ValueError:
                wait = 2 ** min(attempt, 6)
            time.sleep(min(wait, 300))
            continue
        break
    if r is not None and r.status_code == 400 and "tool_use_failed" in r.text:
        raise MalformedToolCall(r.text[:300])
    if r is None or r.status_code != 200:
        raise LLMError(f"{r.status_code if r is not None else '?'}: {r.text[:400] if r is not None else ''}")
    try:
        data = r.json()
        msg = data["choices"][0]["message"]
    except (ValueError, KeyError, IndexError) as e:
        raise LLMError(f"bad response body: {r.text[:200]}") from e
    out = {"role": "assistant", "content": msg.get("content") or "",
           "tool_calls": msg.get("tool_calls") or [], "usage": data.get("usage", {})}
    cfile.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out
