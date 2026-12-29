from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from app.config import get_settings

PROMPT_DIR = Path(__file__).resolve().parent / "prompts"


def load_prompt(name: str) -> str:
    path = PROMPT_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.calls = 0

    @property
    def demo_mode(self) -> bool:
        return not self.settings.live_llm_configured

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        if self.demo_mode:
            return None
        if self.calls >= self.settings.llm_max_calls_per_workflow:
            return None
        self.calls += 1
        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.llm_model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt[:12000]},
            ],
        }
        try:
            with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception:
            return None
