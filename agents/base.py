from __future__ import annotations

from typing import Any

from agents.llm import LLMClient
from agents.schemas import AgentResult


class BaseAgent:
    name = "base"
    allowed_tools: tuple[str, ...] = ()

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    def run(self, context: dict[str, Any]) -> AgentResult:
        raise NotImplementedError

    def source_label(self) -> str:
        return "demo_deterministic" if self.llm.demo_mode else "hybrid"
