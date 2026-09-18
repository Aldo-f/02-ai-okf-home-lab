#!/usr/bin/env python3
"""LLM answer layer — freellm with OpenRouter free fallback."""

import os
import json


def _call_openrouter(question: str, sources_text: str) -> str | None:
    """Try OpenRouter free model. Returns answer string or None on failure."""
    import urllib.request

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return None
    payload = json.dumps({
        "model": "openrouter/free",
        "messages": [
            {"role": "system", "content": "Answer briefly using only the provided docs."},
            {"role": "user", "content": f"Question: {question}\nSources:\n{sources_text}"}
        ],
        "temperature": 0.3,
        "max_tokens": 400,
    }).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read())
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        _log_failure(question, f"openrouter: {e}")
        return None


def _call_freellm(question: str, sources_text: str) -> str | None:
    """Call freellm. Returns answer string or None on failure."""
    import urllib.request

    key = os.environ.get("FREELLM_API_KEY") or os.environ.get("RAG_API_KEY")
    if not key:
        return None
    payload = json.dumps({
        "model": "auto",
        "messages": [
            {"role": "system", "content": "Answer briefly using only the provided docs."},
            {"role": "user", "content": f"Question: {question}\nSources:\n{sources_text}"}
        ],
        "temperature": 0.3,
        "max_tokens": 400,
    }).encode()
    req = urllib.request.Request(
        "https://freellm.aldof.duckdns.org/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read())
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        _log_failure(question, f"freellm: {e}")
        return None


def _log_failure(question: str, error: str):
    try:
        log_dir = os.path.join(os.path.dirname(__file__), "..", "logs", "chat")
        os.makedirs(log_dir, exist_ok=True)
        import datetime
        with open(os.path.join(log_dir, "llm_failures.jsonl"), "a") as f:
            f.write(json.dumps({
                "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "question": question,
                "error": error
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _generate_answer(sources_text: str, question: str, api_key: str = None) -> str:
    """Generate grounded answer with freellm primary, OpenRouter free fallback."""
    # Try freellm first
    answer = _call_freellm(question, sources_text)
    if answer:
        return answer

    # Fallback to OpenRouter free
    answer = _call_openrouter(question, sources_text)
    if answer:
        return answer

    # No LLM available — return raw snippet
    return f"Based on the documentation:\n\n{sources_text}"
