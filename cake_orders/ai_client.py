import json
import os
from typing import Optional
from urllib import error, request


def ai_enabled() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def _extract_output_text(payload: dict) -> str:
    text = payload.get("output_text")
    if isinstance(text, str) and text.strip():
        return text.strip()

    output = payload.get("output", [])
    for item in output:
        for content in item.get("content", []):
            candidate = content.get("text")
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
    return ""


def generate_ai_reply(
    *,
    message: str,
    system_prompt: str,
    history: list[dict],
    timeout_seconds: int = 20,
) -> Optional[str]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    messages = [
        {
            "role": "system",
            "content": [{"type": "input_text", "text": system_prompt}],
        }
    ]

    for item in history[-8:]:
        role = "assistant" if item.get("role") == "assistant" else "user"
        text = (item.get("text") or "").strip()
        if text:
            messages.append(
                {
                    "role": role,
                    "content": [{"type": "input_text", "text": text}],
                }
            )

    messages.append(
        {
            "role": "user",
            "content": [{"type": "input_text", "text": message}],
        }
    )

    body = {
        "model": model,
        "input": messages,
        "temperature": 0.3,
        "max_output_tokens": 350,
    }

    req = request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with request.urlopen(req, timeout=timeout_seconds) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            text = _extract_output_text(payload)
            return text or None
    except (error.URLError, error.HTTPError, TimeoutError, json.JSONDecodeError):
        return None
