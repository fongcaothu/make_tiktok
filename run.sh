#!/usr/bin/env bash
# Chạy bàn dựng: ./run.sh [--port 8799] [các cờ khác của webui.py]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PATH="$HOME/.local/bin:$PATH"
cd "$ROOT"
[[ " $* " == *" --port "* ]] || set -- --port 8799 "$@"
exec uv run --no-project --python 3.14 python files/web/webui.py "$@"
