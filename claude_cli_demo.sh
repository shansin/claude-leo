#!/bin/bash

# --- Environment Configuration ---
export ANTHROPIC_BASE_URL="http://localhost:11434"
export ANTHROPIC_AUTH_TOKEN="ollama"
export ANTHROPIC_API_KEY="dummy_key"
export ANTHROPIC_DEFAULT_OPUS_MODEL="glm-4.7-flash"
export ANTHROPIC_DEFAULT_SONNET_MODEL="glm-4.7-flash"
export ANTHROPIC_DEFAULT_HAIKU_MODEL="glm-4.7-flash"

# Check if an argument was provided
if [ -z "$1" ]; then
    echo "Usage: $0 \"your prompt here\""
    exit 1
fi

# Store the command line arguments
PROMPT="$@"

# Ask Claude using the dynamic prompt
#JSON_OUTPUT=$(claude -p "$PROMPT" --output-format json)
TEXT_OUTPUT=$(claude -p "$PROMPT" --output-format text)

# Extract just the result field
#OUTPUT=$(echo "$JSON_OUTPUT" | jq -r '.result')
OUTPUT=$(echo "$TEXT_OUTPUT")

echo "$OUTPUT"
