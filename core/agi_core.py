"""Compatibility facade over STARLITE's supported local assistant."""

from __future__ import annotations

from typing import Sequence

from starlite_brain import StarliteBrain


class AGISystem:
    """Keep the former AGISystem call shape over the supported brain."""

    def __init__(self, agent_id: str = "ST-01", brain: StarliteBrain | None = None) -> None:
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("agent_id must be a non-empty string")
        self.agent_id = agent_id.strip()
        self.brain = brain if brain is not None else StarliteBrain()

    def forward(
        self,
        text: str | Sequence[str] | None = None,
        image: Sequence[str] | None = None,
    ) -> str:
        if image:
            raise NotImplementedError("image understanding is not implemented by the configured text model")
        if isinstance(text, str):
            prompt = text
        elif isinstance(text, Sequence) and not isinstance(text, (bytes, bytearray)):
            if not all(isinstance(item, str) for item in text):
                raise ValueError("text sequences may contain only strings")
            prompt = "\n".join(text)
        else:
            raise ValueError("provide a text string or a sequence of text strings")
        return self.brain.chat(prompt)

    def process(self, input_data: str | Sequence[str]) -> str:
        return self.forward(text=input_data)

    def get_status(self) -> dict:
        return self.brain.get_status()

    __call__ = forward
