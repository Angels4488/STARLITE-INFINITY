"""Compatibility entrypoint for STARLITE's optional two-model review flow."""

from __future__ import annotations

import argparse
import asyncio

from agi_config import AGIConfig
from core.twins_link import run_siamese_twins


class Overmind:
    """Run a local draft-and-review pass without simulated autonomous agents."""

    def __init__(self, config: AGIConfig | None = None) -> None:
        self.config = config if config is not None else AGIConfig.default()

    async def handle_user(self, user_input: str) -> dict[str, str]:
        if not isinstance(user_input, str) or not user_input.strip():
            raise ValueError("user_input must be a non-empty string")
        draft, review = await asyncio.to_thread(
            run_siamese_twins,
            user_input,
            self.config.MODEL_NAME,
            self.config.REFLECTOR_MODEL,
            self.config.OLLAMA_URL,
        )
        return {"starlite": draft, "aurora": review}


async def _run_interactive(overmind: Overmind, prompt: str | None) -> None:
    if prompt is not None:
        result = await overmind.handle_user(prompt)
        print(f"[STARLITE]\n{result['starlite']}\n")
        print(f"[AURORA REVIEW]\n{result['aurora']}")
        return

    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if user_input.lower() in {"exit", "quit"}:
            return
        if not user_input:
            continue
        try:
            result = await overmind.handle_user(user_input)
        except (RuntimeError, ValueError) as exc:
            print(f"starlite error> {exc}")
            continue
        print(f"[STARLITE]\n{result['starlite']}\n")
        print(f"[AURORA REVIEW]\n{result['aurora']}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run STARLITE's local two-model review")
    parser.add_argument("prompt", nargs="?", help="one prompt; omit for interactive mode")
    args = parser.parse_args()
    try:
        asyncio.run(_run_interactive(Overmind(), args.prompt))
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"starlite error> {exc}\n")


if __name__ == "__main__":
    main()
