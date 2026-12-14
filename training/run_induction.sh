#!/usr/bin/env bash
# Reproduce Web2BigTable offline skill induction strictly from data/revision/
#
# Examples:
#   ./training/run_induction.sh
#   ./training/run_induction.sh --wide-limit 5 --deep-limit 5 --seed 0
#   ./training/run_induction.sh --orchestrator-model Qwen/Qwen3-32B --worker-model Qwen/Qwen3-32B --base-url http://localhost:8000/v1

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

if command -v uv &>/dev/null && [[ -f "$PROJECT_ROOT/pyproject.toml" ]]; then
    PY="uv run python"
else
    PY="python3"
fi

exec $PY training/induce_skills.py "$@"
