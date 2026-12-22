#!/usr/bin/env bash
set -Eeuo pipefail
LLM_HOME="${LLM_HOME:-$HOME/local-llm}"; echo "Target preflight for $LLM_HOME"
for c in nvidia-smi docker nvidia-ctk socat nsenter python3 uv; do command -v "$c" >/dev/null && echo "PASS $c" || echo "DEFER $c missing"; done
command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader || echo "DEFER GPU validation"
echo "Deferred until approval: render systemd, edit PATH, enable services, download models."
echo "Remote: ssh -L 3484:127.0.0.1:3484 -L 8080:127.0.0.1:8080 user@ubuntu-tailscale-host"

