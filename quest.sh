#!/usr/bin/env bash
# Startet die Quest-App und öffnet den Browser.
set -euo pipefail
cd "$(dirname "$0")"

VAULT="${1:-$HOME/Documents/obsidian-vault}"
shift || true

PORT=8765
( sleep 1.2; command -v xdg-open >/dev/null && xdg-open "http://127.0.0.1:$PORT" >/dev/null 2>&1 || true ) &

exec python3 server.py --vault "$VAULT" --port "$PORT" "$@"
