"""Compatibility wrapper exposing ZERO's working local request pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .zero_core import ZeroAGI


class ZeroAgentWrapper:
    def __init__(self, core: ZeroAGI | None = None) -> None:
        self.name = "ZERO"
        self.core = core if core is not None else ZeroAGI(state_dir=Path.home() / ".starlite")

    def think_and_act(self, text_prompt: str) -> dict[str, Any]:
        result = self.core.process(text_prompt)
        return {
            "final_response": result["output"],
            "source_agent": self.name,
            "cycle": result["cycle"],
            "task_type": result["task_type"],
            "plan": result["plan"],
            "risk_flags": result["risk_flags"],
            "requires_caution": result["requires_caution"],
            "state_file_path": result["state_file_path"],
        }

    def get_status(self) -> dict[str, Any]:
        return self.core.get_status()
