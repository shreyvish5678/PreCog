#!/usr/bin/env bash

set -euo pipefail

CONFIG_DIR="$HOME/.precog"
CONFIG_FILE="$CONFIG_DIR/config.json"

mkdir -p "$CONFIG_DIR"

echo "PreCog config setup"
echo

read -rp "Enter base URL: " BASE_URL
read -rsp "Enter API key/auth token: " API_KEY
echo
read -rp "Enter opus model: " OPUS_MODEL
read -rp "Enter sonnet model: " SONNET_MODEL
read -rp "Enter haiku model: " HAIKU_MODEL

cat > "$CONFIG_FILE" <<EOF
{
  "ANTHROPIC_BASE_URL": "$BASE_URL",
  "ANTHROPIC_API_KEY": "$API_KEY",
  "ANTHROPIC_AUTH_TOKEN": "$API_KEY",
  "ANTHROPIC_DEFAULT_OPUS_MODEL": "$OPUS_MODEL",
  "ANTHROPIC_DEFAULT_SONNET_MODEL": "$SONNET_MODEL",
  "ANTHROPIC_DEFAULT_HAIKU_MODEL": "$HAIKU_MODEL"
}
EOF

echo
echo "Config written to: $CONFIG_FILE"