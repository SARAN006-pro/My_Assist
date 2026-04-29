"""
interface/display.py — Terminal display using Rich.

All terminal output is centralised here.
The agent, tools, and voice modules call display methods — they never print directly.

Encoding note: Windows console uses cp1252 by default. We use ASCII-safe
characters and force UTF-8 output to avoid UnicodeEncodeError.
"""

from __future__ import annotations
import sys
import io
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box
from config import cfg

# Force UTF-8 encoding on Windows to avoid UnicodeEncodeError with emoji/symbols
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

console = Console()


class Display:
    """Renders all JARVIS output to the terminal with consistent styling."""

    # ── Session lifecycle ─────────────────────────────────────────────────────

    def startup(self) -> None:
        model_name = cfg.GROQ_MODEL
        console.print()
        console.print(Panel.fit(
            f"[bold cyan]J.A.R.V.I.S[/]\n"
            f"[dim]Just A Rather Very Intelligent System[/]\n"
            f"[dim]Model: {model_name}[/]",
            border_style="cyan",
            box=box.DOUBLE,
        ))
        console.print()

    def shutdown(self) -> None:
        console.print()
        console.rule("[dim]JARVIS offline[/]", style="dim")

    # ── Voice states ──────────────────────────────────────────────────────────

    def listening(self) -> None:
        console.print("[bold green]> Listening...[/]")

    def processing_voice(self) -> None:
        console.print("[dim]  Processing audio...[/]")

    def waiting_for_wake(self, wake_word: str) -> None:
        console.print(f"[dim]  Waiting for wake word: '{wake_word}'...[/]")

    # ── Conversation ──────────────────────────────────────────────────────────

    def user_input(self, text: str) -> None:
        console.print()
        console.print(f"[bold white]You:[/] [white]{text}[/]")

    def jarvis_response(self, text: str) -> None:
        console.print()
        console.print(Panel(
            Text(text, style="cyan"),
            title=f"[bold cyan]{cfg.NAME}[/]",
            border_style="cyan",
            box=box.ROUNDED,
        ))

    # ── Agent loop ────────────────────────────────────────────────────────────

    def thinking(self, iteration: int) -> None:
        console.print(f"[dim]  > Step {iteration}...[/]")

    def tool_call(self, tool_name: str, inputs: dict) -> None:
        inputs_preview = ""
        if inputs:
            inputs_preview = ", ".join(
                f"{k}={str(v)[:60]!r}" for k, v in list(inputs.items())[:3]
            )
        console.print(f"  [bold yellow]* {tool_name}[/][dim]({inputs_preview})[/]")

    def tool_result(self, tool_name: str, result: str, success: bool) -> None:
        icon  = "OK" if success else "FAIL"
        color = "green" if success else "red"
        preview = result[:120] + "..." if len(result) > 120 else result
        console.print(f"  [{color}]{icon}[/]  {preview}")

    # ── Utility ───────────────────────────────────────────────────────────────

    def warn(self, message: str) -> None:
        console.print(f"[yellow]WARNING: {message}[/]")

    def error(self, message: str) -> None:
        console.print(f"[red]ERROR: {message}[/]")

    def info(self, message: str) -> None:
        console.print(f"[dim]{message}[/]")

    def prompt(self) -> str:
        """Text-mode input prompt."""
        console.print()
        return console.input("[bold cyan]>[/] ").strip()