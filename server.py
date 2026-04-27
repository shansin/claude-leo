"""
claude-leo FIFO server

A long-running Python server that reads prompts from a Unix FIFO (named pipe)
and writes LLM responses to another FIFO via the `claude` CLI.

Other programs can interact with the LLM by simply writing to / reading from
these pipes — no SDK needed, just like the original claude_cli.sh.

Usage:
    uv run server.py
"""

import os
import signal
import stat
import subprocess
import sys

from dotenv import load_dotenv

# ─── Configuration ───────────────────────────────────────────────────────────

load_dotenv()

FIFO_INPUT = os.getenv("FIFO_INPUT", "/tmp/claude-leo-in.fifo")
FIFO_OUTPUT = os.getenv("FIFO_OUTPUT", "/tmp/claude-leo-out.fifo")
OUTPUT_FORMAT = os.getenv("OUTPUT_FORMAT", "text")
CLAUDE_PERMISSION_MODE = os.getenv("CLAUDE_PERMISSION_MODE")
MAX_PROMPT_BYTES = 1 * 1024 * 1024  # 1 MiB — guard against runaway writers



# These are passed through to the claude CLI subprocess via the environment.
# See .env for the full list (ANTHROPIC_BASE_URL, ANTHROPIC_API_KEY, etc.)

# ─── Logging ─────────────────────────────────────────────────────────────────


def log(msg: str) -> None:
    """Log a message to stderr so it doesn't interfere with FIFO I/O."""
    print(f"[claude-leo] {msg}", file=sys.stderr, flush=True)


# ─── FIFO helpers ────────────────────────────────────────────────────────────


def ensure_fifo(path: str) -> None:
    """Create a FIFO at *path* if one doesn't already exist."""
    try:
        os.mkfifo(path)
        log(f"Created FIFO: {path}")
    except FileExistsError:
        if not stat.S_ISFIFO(os.stat(path).st_mode):
            raise RuntimeError(f"{path} exists but is not a FIFO")
        log(f"FIFO already exists, skipping: {path}")


def cleanup_fifos() -> None:
    """Remove FIFOs created by this server."""
    for path in (FIFO_INPUT, FIFO_OUTPUT):
        try:
            if stat.S_ISFIFO(os.stat(path).st_mode):
                os.unlink(path)
                log(f"Removed FIFO: {path}")
        except OSError as exc:
            log(f"Warning: could not remove {path}: {exc}")


# ─── Claude CLI ──────────────────────────────────────────────────────────────


def ask_claude(prompt: str) -> str:
    """Call `claude -p` exactly like claude_cli.sh and return the text output."""
    log(f"Sending prompt ({len(prompt)} chars) to claude CLI…")
    try:
        cmd = ["claude", "-p", prompt, "--output-format", OUTPUT_FORMAT]
        if CLAUDE_PERMISSION_MODE:
            cmd += ["--permission-mode", CLAUDE_PERMISSION_MODE]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=os.environ,  # forwards ANTHROPIC_* env vars from .env
        )
        if result.returncode != 0:
            error_msg = f"[ERROR] claude exited {result.returncode}: {result.stderr.strip()}"
            log(error_msg)
            return error_msg

        output = result.stdout.strip()
        log(f"Received response ({len(output)} chars)")
        return output
    except FileNotFoundError:
        error_msg = "[ERROR] 'claude' CLI not found. Is it installed and on PATH?"
        log(error_msg)
        return error_msg
    except Exception as exc:
        error_msg = f"[ERROR] claude CLI call failed: {exc}"
        log(error_msg)
        return error_msg


# ─── Main loop ───────────────────────────────────────────────────────────────



def _handle_signal(signum: int, _frame) -> None:
    sig_name = signal.Signals(signum).name
    log(f"Received {sig_name}, shutting down…")
    cleanup_fifos()
    log("Goodbye!")
    sys.exit(0)


def main() -> None:
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    log("Starting claude-leo FIFO server")
    log(f"  Input FIFO:  {FIFO_INPUT}")
    log(f"  Output FIFO: {FIFO_OUTPUT}")
    log(f"  Output fmt:  {OUTPUT_FORMAT}")
    log(f"  Permission:  {CLAUDE_PERMISSION_MODE or '(not set — claude default)'}")

    ensure_fifo(FIFO_INPUT)
    ensure_fifo(FIFO_OUTPUT)

    log("Ready — waiting for prompts…")

    while True:
        try:
            # Block until a writer opens the input FIFO
            with open(FIFO_INPUT, "r") as fifo_in:
                prompt = fifo_in.read(MAX_PROMPT_BYTES).strip()

            if not prompt:
                log("Received empty prompt, skipping")
                continue

            # Call claude CLI (just like claude_cli.sh)
            response = ask_claude(prompt)

            # Write response to output FIFO
            with open(FIFO_OUTPUT, "w") as fifo_out:
                fifo_out.write(response)

            log("Response written to output FIFO")

        except OSError as exc:
            log(f"FIFO I/O error: {exc}")
        except Exception as exc:
            log(f"Unexpected error: {exc}")


if __name__ == "__main__":
    main()
