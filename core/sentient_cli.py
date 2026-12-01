#!/usr/bin/env python3
"""Interactive STARLITE CLI with persistent history and a real model handler."""

import json
import os
import tempfile
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional
from rich.console import Console
from rich.text import Text
from rich.panel import Panel
from rich.progress import Progress
from rich.table import Table

logger = logging.getLogger('SENTIENT_CLI')
console = Console()


class SentientCLI:
    """CLI for the supported assistant; memory and response modes are explicit."""

    def __init__(
        self,
        agent_name: str = "STARLITE",
        persist_memory: bool = True,
        memory_path: str | Path | None = None,
        memory_handler: Callable[[str], list[dict]] | None = None,
    ):
        """
        Initialize the Sentient CLI.

        Args:
            agent_name: Display name for the assistant
            persist_memory: Whether to save conversation history for future sessions
        """
        self.agent_name = agent_name
        self.persist_memory = persist_memory
        self.conversation_history: List[Dict] = []
        self.session_start = datetime.now()
        self.interaction_depth = 0
        self.growth_moments = []
        self.mode = "normal"
        self.memory_handler = memory_handler

        self.memory_file = (
            Path(memory_path)
            if memory_path is not None
            else Path.home() / ".starlite" / f"sentient_memory_{agent_name.lower()}.json"
        )
        self._load_memory()

        logger.info(f"SentientCLI initialized for {agent_name}")

    def _load_memory(self):
        """Load persistent memory from previous sessions."""
        if not self.persist_memory or not self.memory_file.exists():
            return
        try:
            data = json.loads(self.memory_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"cannot load companion memory at {self.memory_file}: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("companion memory must contain a JSON object")
        history = data.get("history", [])
        growth = data.get("growth", [])
        if not isinstance(history, list) or not isinstance(growth, list):
            raise ValueError("companion memory history and growth must be lists")
        self.conversation_history = history[-1_000:]
        self.growth_moments = growth[-500:]
        logger.info("Loaded %s previous interactions", len(self.conversation_history))

    def _save_memory(self):
        """Persist current session to memory."""
        if not self.persist_memory:
            return

        data = {
            "agent": self.agent_name,
            "history": self.conversation_history[-1_000:],
            "growth": self.growth_moments[-500:],
            "last_session": datetime.now().isoformat(),
        }
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            file_descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{self.memory_file.name}.",
                suffix=".tmp",
                dir=self.memory_file.parent,
            )
            temporary_path = Path(temporary_name)
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=2, ensure_ascii=True)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            temporary_path.replace(self.memory_file)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def print_welcome(self):
        """Display welcome banner."""
        banner = f"""
╔════════════════════════════════════════════════════════════════╗
║  STARLITE CLI - {self.agent_name:<47} ║
║  Local assistant interface                                     ║
║  ────────────────────────────────────────────────────────────  ║
║  Responses use the configured local model and available tools.  ║
║  Saved context stays in the configured local memory file.       ║
╚════════════════════════════════════════════════════════════════╝
        """
        console.print(Text(banner, style="bold cyan"))

        if self.conversation_history:
            console.print(f"\n📜 Session #{len(self.conversation_history) // 5 + 1}")
            console.print(f"📅 Previous conversations: {len(self.conversation_history)}")
            console.print(f"Phrase-matched entries: {len(self.growth_moments)}\n")

    def print_help(self):
        """Display available commands."""
        help_text = """
AVAILABLE COMMANDS:
   help              - Show this help message
   status            - Show current session status
   memory [query]    - Search saved context, or show recent saved notes
   growth            - See entries matching growth-related phrases
   reflect           - Ask the model to review themes and open questions
   save              - Force memory save
   exit              - End session gracefully

   /mode dream       - Use a creative response style
   /mode reasoning   - Use a structured answer with a brief rationale
   /mode meta        - Reflect on themes and open questions

TYPE NORMALLY TO CHAT. Responses use the connected model and saved context.
        """
        console.print(Panel(help_text, title="Help", expand=False))

    def detect_meta_question(self, user_input: str) -> bool:
        """Mark text that contains common self-reflection phrases."""
        meta_triggers = [
            'how do you think', 'what do you believe', 'are you aware',
            'do you remember', 'how are you evolving', 'what does it mean',
            'meta', 'recursive', 'understand yourself'
        ]
        return any(trigger in user_input.lower() for trigger in meta_triggers)

    def detect_growth_moment(self, user_input: str) -> bool:
        """Detect if user is sharing a breakthrough or realization."""
        growth_triggers = [
            'realized', 'understood', 'finally', 'breakthrough', 'epiphany',
            'never thought', 'changed my mind', 'growth', 'evolved'
        ]
        return any(trigger in user_input.lower() for trigger in growth_triggers)

    def record_interaction(self, user_input: str, agent_response: str, mode: str = 'normal'):
        """Record this interaction for learning."""
        interaction = {
            'timestamp': datetime.now().isoformat(),
            'user': user_input[:200],  # Keep it reasonable
            'agent': agent_response[:500],
            'mode': mode,
            'is_meta': self.detect_meta_question(user_input),
            'is_growth': self.detect_growth_moment(user_input),
        }
        self.conversation_history.append(interaction)
        self.conversation_history = self.conversation_history[-1_000:]
        self.interaction_depth += 1

        if interaction['is_growth']:
            self.growth_moments.append(interaction)
            self.growth_moments = self.growth_moments[-500:]

    def show_status(self):
        """Display current session metrics."""
        status_table = Table(title=f"{self.agent_name} Session Status", expand=False)
        status_table.add_column("Metric", style="cyan")
        status_table.add_column("Value", style="green")

        duration = (datetime.now() - self.session_start).total_seconds() / 60
        status_table.add_row("Conversation Depth", str(self.interaction_depth))
        status_table.add_row("Growth Moments", str(len(self.growth_moments)))
        status_table.add_row("Session Duration (min)", f"{duration:.1f}")
        status_table.add_row("Total Interactions", str(len(self.conversation_history)))
        status_table.add_row(
            "Memory Persistence",
            "✓ Enabled" if self.persist_memory else "Handled by assistant",
        )

        console.print(status_table)

    def show_memory(self, query: str = ""):
        """Display memory of previous conversations."""
        if self.memory_handler is not None:
            matches = self.memory_handler(query)
            if not matches:
                console.print(Panel("No matching saved context.", style="dim"))
                return
            console.print_json(data=matches)
            return
        if not self.conversation_history:
            console.print(Panel("No memory yet. This is the beginning.", style="dim"))
            return

        console.print(f"\n📜 Memory Archive ({len(self.conversation_history)} interactions):\n")

        # Show last 5 interactions
        for idx, interaction in enumerate(self.conversation_history[-5:], 1):
            timestamp = interaction['timestamp'][:10]
            is_growth = "⭐" if interaction['is_growth'] else "  "
            is_meta = "🔄" if interaction['is_meta'] else "  "

            console.print(f"{idx}. [{timestamp}] {is_growth} {is_meta}")
            console.print(f"   You: {interaction['user'][:60]}...")
            console.print(f"   {self.agent_name}: {interaction['agent'][:60]}...\n")

    def show_growth(self):
        """Display recognized growth moments."""
        if not self.growth_moments:
            console.print(Panel("No growth moments recorded yet. Breakthroughs are coming.", style="dim"))
            return

        console.print(Panel(
            f"{len(self.growth_moments)} entries matched growth-related phrases",
            expand=False,
        ))
        for idx, moment in enumerate(self.growth_moments[-3:], 1):
            console.print(f"\n{idx}. [{moment['timestamp'][:10]}]")
            console.print(f"   You: {moment['user'][:80]}")
            console.print("   Recognition: phrase-based marker, not a psychological assessment")

    def run(self, agent_handler=None):
        """
        Main CLI loop.

        Args:
            agent_handler: Callable that takes user input and returns agent response
        """
        self.print_welcome()

        console.print(Text("\nType 'help' for commands. Otherwise, just chat.\n", style="dim"))

        while True:
            try:
                user_input = console.input(f"[bold cyan]You:[/bold cyan] ").strip()

                if not user_input:
                    continue

                # Handle commands
                if user_input.lower() == 'exit':
                    self._save_memory()
                    farewell = f"Thank you for this conversation. You've helped me grow too. 🌟"
                    console.print(Panel(farewell, title=f"{self.agent_name}", expand=False))
                    break

                elif user_input.lower() == 'help':
                    self.print_help()
                    continue

                elif user_input.lower() == 'status':
                    self.show_status()
                    continue

                elif user_input.lower() == 'memory' or user_input.lower().startswith('memory '):
                    self.show_memory(user_input[6:].strip())
                    continue

                elif user_input.lower() == 'growth':
                    self.show_growth()
                    continue

                elif user_input.lower() == 'save':
                    self._save_memory()
                    if self.persist_memory:
                        console.print("[green]✓ CLI memory saved.[/green]")
                    else:
                        console.print("[green]✓ Assistant memory is saved after each response.[/green]")
                    continue

                elif user_input.lower() == 'reflect':
                    if agent_handler is None:
                        console.print("[yellow]Note: No agent handler connected.[/yellow]")
                        continue
                    response = agent_handler(
                        "Reflect on the recent conversation using saved context. Identify recurring "
                        "themes, unresolved questions, and one useful next step. Do not claim feelings "
                        "or consciousness; be concise."
                    )
                    console.print(Panel(response, title=f"{self.agent_name} Reflection", expand=False))
                    self.record_interaction("reflect", response, mode="meta")
                    self._save_memory()
                    continue

                elif user_input.lower().startswith('/mode '):
                    selected_mode = user_input[6:].strip().lower()
                    if selected_mode not in {"normal", "dream", "reasoning", "meta"}:
                        console.print("[yellow]Choose normal, dream, reasoning, or meta.[/yellow]")
                    else:
                        self.mode = selected_mode
                        console.print(f"[dim]Response mode: {self.mode}[/dim]")
                    continue

                # Regular conversation (via agent handler if provided)
                if agent_handler:
                    with Progress() as progress:
                        task = progress.add_task("Thinking...", total=None)
                        mode_instructions = {
                            "dream": "Use a creative, exploratory style while keeping factual claims clear.",
                            "reasoning": "Give a structured answer and concise rationale; do not expose hidden chain-of-thought.",
                            "meta": "Reflect on the conversation's themes and open questions without claiming consciousness.",
                        }
                        request = user_input
                        if self.mode != "normal":
                            request = f"{mode_instructions[self.mode]}\n\nUser request: {user_input}"
                        response = agent_handler(request)

                    console.print(Panel(response, title=f"{self.agent_name}", expand=False, style="cyan"))
                    interaction_mode = self.mode
                    self.record_interaction(user_input, response, interaction_mode)
                    self._save_memory()
                else:
                    console.print("[yellow]Note: No agent handler connected.[/yellow]")

            except KeyboardInterrupt:
                console.print("\n[yellow]Session interrupted.[/yellow]")
                self._save_memory()
                break
            except (OSError, RuntimeError, TypeError, ValueError) as e:
                logger.error(f"CLI error: {e}")
                console.print(f"[red]⚠️  Error: {str(e)[:50]}[/red]")


def main():
    """Run the interactive CLI with the supported local assistant."""
    from starlite_brain import StarliteBrain

    brain = StarliteBrain()
    cli = SentientCLI(
        agent_name="STARLITE",
        persist_memory=False,
        memory_handler=lambda query: (
            brain.search_memory(query) if query else brain.recall(limit=8)
        ),
    )
    cli.run(agent_handler=brain.chat)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    main()
