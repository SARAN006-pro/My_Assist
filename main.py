"""
main.py — JARVIS Entry Point.

Usage:
    python main.py              # voice mode (microphone)
    python main.py --text       # text mode (keyboard)
    python main.py --once "..."  # single task and exit
    python main.py --verbose     # show full tool traces

JARVIS supports both voice and text input at runtime — switch any time
by typing 'voice' or 'text' at the prompt.
"""

from __future__ import annotations
import sys
import argparse
import signal

# ── Path setup (run from the jarvis/ directory) ────────────────────────────────
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import cfg
from interface.display import Display


# ── Argument parsing ───────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="jarvis",
        description="JARVIS — Personal AI Assistant",
    )
    parser.add_argument(
        "--text", "-t",
        action="store_true",
        help="Use keyboard input instead of microphone (no voice hardware needed)",
    )
    parser.add_argument(
        "--once", "-o",
        metavar="TASK",
        help="Run a single task and exit",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed tool execution traces",
    )
    parser.add_argument(
        "--no-voice-out",
        action="store_true",
        help="Disable text-to-speech output (display only)",
    )
    return parser.parse_args()


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    # Validate config before importing anything that needs the API key
    try:
        cfg.validate()
    except RuntimeError as exc:
        print(f"\nERROR: {exc}\n", file=sys.stderr)
        sys.exit(1)

    # Lazy imports after config validation
    import jarvis as platform
    from voice.speaker import create_speaker

    agent, display = platform.build_jarvis()
    display.startup()

    # ── Speaker setup ──────────────────────────────────────────────────────
    speaker = None
    if not args.no_voice_out:
        try:
            speaker = create_speaker()
            display.info(f"Voice output: {'ElevenLabs' if cfg.USE_ELEVENLABS else 'pyttsx3'}")
        except Exception as exc:
            display.warn(f"Voice output unavailable: {exc}")

    def speak(text: str) -> None:
        if speaker and text:
            speaker.speak(text)

    # ── Single-shot mode ───────────────────────────────────────────────────
    if args.once:
        response = agent.run(args.once)
        speak(response)
        return

    # ── Voice or text mode ─────────────────────────────────────────────────
    use_voice = not args.text
    listener  = None

    if use_voice:
        try:
            from voice.listener import Listener
            listener = Listener(display)
            display.info("Voice input: microphone active")
        except RuntimeError as exc:
            display.warn(f"Microphone unavailable: {exc}")
            display.warn("Falling back to text input mode.")
            use_voice = False

    if use_voice:
        display.info(f"Say '{cfg.WAKE_WORD}' to activate, or speak your task directly.")
    else:
        display.info("Text mode active. Type your task and press Enter.")
        display.info("Commands: 'exit' | 'quit' | 'voice' | 'history' | 'help'")

    speak(f"JARVIS online. How can I assist you, sir?")

    # ── Graceful shutdown on Ctrl-C ────────────────────────────────────────
    def _handle_interrupt(sig, frame):
        display.shutdown()
        speak("Going offline. Goodbye, sir.")
        sys.exit(0)

    signal.signal(signal.SIGINT, _handle_interrupt)

    # ── Main REPL loop ─────────────────────────────────────────────────────
    while True:
        try:
            # Get input
            if use_voice:
                task = listener.listen()
                if task is None:
                    continue  # timeout — keep listening
            else:
                task = display.prompt()

            if not task:
                continue

            # ── Built-in commands ──────────────────────────────────────────
            task_lower = task.lower().strip()

            if task_lower in ("exit", "quit", "goodbye", "bye"):
                display.shutdown()
                speak("Shutting down. Goodbye, sir.")
                break

            if task_lower == "voice" and not use_voice:
                if listener is None:
                    try:
                        from voice.listener import Listener
                        listener = Listener(display)
                    except RuntimeError as exc:
                        display.warn(str(exc))
                        continue
                use_voice = True
                display.info("Switched to voice input.")
                speak("Voice mode activated.")
                continue

            if task_lower == "text":
                use_voice = False
                display.info("Switched to text input.")
                continue

            if task_lower == "history":
                display.info(agent.session.summary())
                continue

            if task_lower == "help":
                _print_help(display)
                continue

            # ── Run task through agent ─────────────────────────────────────
            response = agent.run(task)
            speak(response)

        except KeyboardInterrupt:
            display.shutdown()
            speak("Going offline. Goodbye, sir.")
            break
        except Exception as exc:
            display.error(f"Unexpected error: {exc}")
            if args.verbose:
                import traceback
                traceback.print_exc()


# ── Help ───────────────────────────────────────────────────────────────────────

def _print_help(display: Display) -> None:
    display.info(
        "\n  COMMANDS:\n"
        "    exit / quit    — Shut down JARVIS\n"
        "    voice          — Switch to voice input\n"
        "    text           — Switch to text input\n"
        "    history        — Show this session's tool calls\n"
        "    help           — Show this message\n\n"
        "  EXAMPLE TASKS:\n"
        "    'Search for the latest news on SpaceX'\n"
        "    'Open Chrome and go to github.com'\n"
        "    'What files are in my Downloads folder?'\n"
        "    'Take a screenshot'\n"
        "    'Write a Python script to rename all .txt files in D:\\\\Docs'\n"
        "    'What's my CPU and RAM usage right now?'\n"
        "    'Copy the text in my clipboard and save it to notes.txt'\n"
    )


if __name__ == "__main__":
    main()
