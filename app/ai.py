from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any, Dict, List

from openai import OpenAI


def _client(api_key: str | None = None) -> OpenAI:
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing. Set it in the Python service environment or send it securely.")
    return OpenAI(api_key=key)


def _extract_text(resp: Any) -> str:
    # The current SDK exposes output_text for Responses API.
    if hasattr(resp, "output_text") and resp.output_text:
        return resp.output_text
    try:
        parts = []
        for item in resp.output:
            for c in item.content:
                if getattr(c, "text", None):
                    parts.append(c.text)
        if parts:
            return "\n".join(parts)
    except Exception:
        pass
    return str(resp)


def strip_json_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def chat_json(system: str, user: str, model: str | None = None, api_key: str | None = None) -> Dict[str, Any]:
    model = model or os.getenv("OPENAI_TEXT_MODEL", "gpt-4.1-mini")
    client = _client(api_key)
    resp = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        text={"format": {"type": "json_object"}},
    )
    text = strip_json_fence(_extract_text(resp))
    return json.loads(text)


def chat_text(system: str, user: str, model: str | None = None, api_key: str | None = None) -> str:
    model = model or os.getenv("OPENAI_TEXT_MODEL", "gpt-4.1-mini")
    client = _client(api_key)
    resp = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return _extract_text(resp)


def generate_image_b64(prompt: str, model: str | None = None, api_key: str | None = None, size: str = "1536x864") -> str:
    model = model or os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")
    client = _client(api_key)
    result = client.images.generate(
        model=model,
        prompt=prompt,
        size=size,
        n=1,
    )
    image = result.data[0]
    b64 = getattr(image, "b64_json", None)
    if b64:
        return b64
    # Some configurations may return a URL; keep this branch explicit.
    raise RuntimeError("Image API did not return base64 data. Configure the image model/API to return b64_json.")
