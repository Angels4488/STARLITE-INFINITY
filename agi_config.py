"""Configuration for the supported local STARLITE assistant."""

from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent


class AGIConfig:
    """Small, side-effect-free settings surface retained for existing imports."""

    NAME = "STARLITE"
    VERSION = "1.0.0"
    NODE_ID = (
        os.getenv("STARLITE_DEVICE_ID")
        or os.getenv("STARLITE_NODE_ID")
        or "LOCAL-WORKSTATION"
    )
    MODEL_NAME = os.getenv("STARLITE_MODEL") or "starlite-infinity"
    REFLECTOR_MODEL = os.getenv("STARLITE_REFLECTOR_MODEL") or "aurora"
    OLLAMA_URL = os.getenv("OLLAMA_URL") or "http://127.0.0.1:11434"
    MEMORY_PATH = Path(
        os.getenv("STARLITE_MEMORY_PATH") or str(ROOT_DIR / "memory" / "starlite_brain.json")
    ).expanduser()

    @classmethod
    def default(cls) -> AGIConfig:
        """Return a settings instance for older integrations."""
        return cls()
