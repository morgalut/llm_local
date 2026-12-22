#!/usr/bin/env bash
set -Eeuo pipefail
LLM_HOME="${LLM_HOME:-$HOME/local-llm}"; out=${1:-"$PWD/local-llm-portable-$(date -u +%Y%m%dT%H%M%SZ).tar"}
tar --exclude='local-llm/models/*' --exclude='local-llm/logs/*' --exclude='local-llm/run/*' --exclude='local-llm/worktrees/*' --exclude='local-llm/src/*' --exclude='local-llm/tools/*' --exclude='local-llm/.staging-venv/*' --exclude='local-llm/.uv-cache/*' --exclude='local-llm/.uv-tools/*' --exclude='local-llm/.uv-bin/*' --exclude='local-llm/.git/*' --exclude='*.env' --exclude='*.token' -cf "$out" -C "$(dirname "$LLM_HOME")" "$(basename "$LLM_HOME")"
echo "Wrote $out"

