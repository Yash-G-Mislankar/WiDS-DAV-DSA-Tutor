"""A thin wrapper around any OpenAI-compatible chat API.

Every LLM call in this project goes through `chat()`. Keeping it in one place means
that later we can log cost/latency, cache answers or swap providers in one line.
"""
from __future__ import annotations

import time

from tutor import config

_client = None
LOG: list[dict] = []


def get_client():
    """Create the API client once and reuse it."""
    global _client
    if _client is None:
        from openai import OpenAI

        if not config.LLM_API_KEY and "localhost" not in config.LLM_BASE_URL:
            raise RuntimeError(
                "LLM_API_KEY is not set. Copy .env.example to .env and fill it in "
                "(see setup/setup_guide.md)."
            )
        _client = OpenAI(
            base_url=config.LLM_BASE_URL,
            api_key=config.LLM_API_KEY or "ollama",
            max_retries=0,
            timeout=90.0,
        )
    return _client


def chat(messages: list[dict], model: str | None = None, temperature: float = 0.0,
         max_tokens: int = 800, retries: int = 3) -> str:
    """Send a list of chat messages and return the assistant's reply as a string.

    messages: e.g. [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]
    """
    model = model or config.LLM_MODEL
    if not model:
        raise RuntimeError("LLM_MODEL is not set in your .env")

    client = get_client()

    for attempt in range(retries):
        try:
            start = time.perf_counter()
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                extra_body={"reasoning_effort": "none"},
            )
            elapsed = time.perf_counter() - start

            usage = getattr(response, "usage", None)
            LOG.append({
                "model": model,
                "latency_s": elapsed,
                "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            })

            return response.choices[0].message.content or ""
        except Exception as e:
            if attempt == retries - 1:
                raise
            wait = 5 * (2 ** attempt)  # 5s, 10s, 20s, ...
            print(f"API error ({type(e).__name__}: {e}). Retrying in {wait}s...", flush=True)
            time.sleep(wait)


def summary() -> None:
    """Print call count, average latency, and token totals from LOG."""
    if not LOG:
        print("No LLM calls logged yet.")
        return

    n = len(LOG)
    avg_latency = sum(entry["latency_s"] for entry in LOG) / n
    total_prompt = sum(entry["prompt_tokens"] for entry in LOG)
    total_completion = sum(entry["completion_tokens"] for entry in LOG)
    total_tokens = total_prompt + total_completion

    print(
        f"Calls: {n} | Avg latency: {avg_latency:.2f}s | "
        f"Total tokens: {total_tokens} (prompt: {total_prompt}, completion: {total_completion}) | "
        f"Avg tokens/call: {total_tokens / n:.1f}"
    )


def ask(question: str, system: str = "You are a helpful tutor for data structures and algorithms.") -> str:
    """Convenience: one question in, one answer out."""
    return chat([{"role": "system", "content": system}, {"role": "user", "content": question}])