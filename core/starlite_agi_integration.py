"""Truthful status and chat facade for the supported STARLITE assistant."""

from __future__ import annotations

import argparse
import json
from typing import Any

from agi_config import AGIConfig
from starlite_brain import StarliteBrain


class STARLITEIntegrationCore:
    """Expose verified host configuration without claiming unimplemented abilities."""

    def __init__(self, brain: StarliteBrain | None = None) -> None:
        self.brain = brain if brain is not None else StarliteBrain()

    def chat(self, user_text: str) -> str:
        return self.brain.chat(user_text)

    def get_system_status(self) -> dict[str, Any]:
        return {
            "system": {
                "name": AGIConfig.NAME,
                "version": AGIConfig.VERSION,
                "host_initialized": True,
                "model": AGIConfig.MODEL_NAME,
                "model_availability": "unverified until a request succeeds",
            },
            "tools": {
                "policy": "repository-scoped and read-only",
                "available": ["read_file", "list_directory", "search_files", "run_shell"],
            },
            "memory": {
                "path": str(self.brain.memory_path),
                "loaded": True,
                "retrieval": "query-ranked saved notes and conversation messages",
            },
            "reasoning": {
                "engine": "ZERO request classification, task planning, and advisory risk cues",
                "requests_analyzed": self.brain.zero.cycle,
            },
        }

    def generate_integration_report(self) -> str:
        return json.dumps(self.get_system_status(), indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run or inspect the STARLITE local assistant")
    parser.add_argument("prompt", nargs="?", help="one prompt; omit for interactive mode")
    parser.add_argument("--status", action="store_true", help="print verified host configuration")
    args = parser.parse_args()
    try:
        integration = STARLITEIntegrationCore()
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"starlite error> {exc}\n")

    if args.status:
        print(integration.generate_integration_report())
        return
    if args.prompt:
        try:
            print(integration.chat(args.prompt))
        except (OSError, RuntimeError, ValueError) as exc:
            parser.exit(1, f"starlite error> {exc}\n")
        return

    while True:
        try:
            prompt = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if prompt.lower() in {"exit", "quit"}:
            return
        if not prompt:
            continue
        try:
            print(f"starlite> {integration.chat(prompt)}")
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"starlite error> {exc}")


if __name__ == "__main__":
    main()
