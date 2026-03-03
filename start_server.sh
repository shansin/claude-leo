#!/bin/bash
set -euo pipefail

# Change to the script's directory so .env is found
cd "$(dirname "$0")"

echo "Starting claude-leo FIFO server…"
uv run server.py
