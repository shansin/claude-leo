# claude-leo

A lightweight Python FIFO server that bridges Unix named pipes to the Claude CLI — letting any program talk to Claude by simply reading and writing files.

The Claude CLI can be backed by **Anthropic's API** or a **local model via Ollama** — claude-leo doesn't care either way.

## How It Works

```
┌──────────────┐       write        ┌─────────────┐      claude -p        ┌─────────────┐
│  Your Script │  ───────────────►  │  claude-leo │  ──────────────────►  │  Claude CLI │
│  or Program  │  ◄───────────────  │   (server)  │  ◄──────────────────  │             │
└──────────────┘       read         └─────────────┘      response         └─────────────┘
         input FIFO ──►                              ◄── output FIFO
```

1. The server creates two FIFOs (named pipes) on startup.
2. A client writes a prompt to the **input FIFO**.
3. The server reads the prompt, shells out to `claude -p`, and writes the response to the **output FIFO**.
4. The client reads the response from the output FIFO.

No SDK, no HTTP — just the filesystem and the Claude CLI.

## Prerequisites

- **Python** ≥ 3.12
- **[uv](https://docs.astral.sh/uv/)** — fast Python package manager
- **[Claude CLI](https://docs.anthropic.com/en/docs/claude-cli)** — must be installed and available on `PATH`, configured for either Anthropic or a local Ollama backend

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/shansin/claude-leo.git
cd claude-leo
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment

Copy the example env file and edit it:

```bash
cp .env.example .env
```

| Variable | Description | Default |
|---|---|---|
| `FIFO_INPUT` | Path to the input named pipe | `/tmp/claude-leo-in.fifo` |
| `FIFO_OUTPUT` | Path to the output named pipe | `/tmp/claude-leo-out.fifo` |
| `OUTPUT_FORMAT` | Claude CLI output format (`text` or `json`) | `text` |

Any `ANTHROPIC_*` variables in `.env` are forwarded to the `claude` subprocess automatically, so you can point the CLI at either Anthropic or a local Ollama instance:

**Anthropic (default)**
```env
ANTHROPIC_API_KEY=sk-ant-...
```

**Ollama (local)**
```env
ANTHROPIC_BASE_URL=http://localhost:11434
ANTHROPIC_API_KEY=ollama
ANTHROPIC_DEFAULT_SONNET_MODEL=qwen2.5:32b
```

## Usage

### Start the server

```bash
./start_server.sh
# or directly:
uv run server.py
```

The server logs to **stderr** so it doesn't interfere with FIFO I/O:

```
[claude-leo] Starting claude-leo FIFO server
[claude-leo]   Input FIFO:  /tmp/claude-leo-in.fifo
[claude-leo]   Output FIFO: /tmp/claude-leo-out.fifo
[claude-leo] Ready — waiting for prompts…
```

### Send a prompt (from another terminal)

```bash
# Write a prompt to the input FIFO
echo "What is the capital of France?" > /tmp/claude-leo-in.fifo

# Read the response from the output FIFO
cat /tmp/claude-leo-out.fifo
```

### Use from a script

```bash
#!/bin/bash
FIFO_IN="/tmp/claude-leo-in.fifo"
FIFO_OUT="/tmp/claude-leo-out.fifo"

echo "run ls -lart on ~" > "$FIFO_IN"
RESPONSE=$(cat "$FIFO_OUT")
echo "Claude output: $RESPONSE"
```

### Quick one-off (no server)

The included `claude_cli_demo.sh` calls the Claude CLI directly without the FIFO server:

```bash
./claude_cli_demo.sh "What is 2 + 2?"
```

### Stop the server

Press `Ctrl+C` or send `SIGTERM`. The server cleans up both FIFOs on exit.

## Project Structure

```
claude-leo/
├── server.py            # Main FIFO server
├── start_server.sh      # Convenience launcher
├── claude_cli_demo.sh   # Standalone CLI demo script
├── pyproject.toml       # Project metadata & dependencies
├── .env.example         # Environment template
└── .gitignore
```

## License

MIT
