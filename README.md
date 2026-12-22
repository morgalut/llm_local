# Local LLM staging bundle

This repository is a portable starting point for a Linux local LLM workstation. The setup script audits an existing installation and offers individual changes. It does **not** yet produce a complete, running gateway in one command. The Dockerfile, model downloader, and gateway template still require target-host verification and completion; see [TARGET_CHECKLIST.md](TARGET_CHECKLIST.md).

## 1. Put the bundle on the destination computer

Use a Linux x86-64 host for the CUDA build described here. Copy this directory to `~/local-llm`. If transferring the staging copy, create an archive on the staging computer:

```bash
cd /home/mor/Desktop/LLM_local
LLM_HOME="$PWD/local-llm" ./local-llm/scripts/export-bundle.sh "$PWD/local-llm-portable.tar"
scp local-llm-portable.tar user@target-host:/tmp/
```

On the target computer, inspect any existing `~/local-llm` before extracting. The archive is intended for an empty destination and excludes models, logs, sockets, worktrees, generated source/build directories, npm tools, virtual environments, and Git history:

```bash
test ! -e "$HOME/local-llm" || { echo 'Existing local-llm: inspect and merge manually'; exit 1; }
tar -tf /tmp/local-llm-portable.tar | head
tar -xf /tmp/local-llm-portable.tar -C "$HOME"
```

If the target already has a copy of this bundle, run its own `scripts/setup-all.sh`; do not extract over it. No script here deletes or replaces existing repositories.

## 2. Audit, then review installation actions

Install prerequisites on the target using its approved package-management procedure: NVIDIA driver/CUDA toolkit (`nvidia-smi`, `nvcc`), Git, CMake, Make, Go, Node/npm, Python 3, and `uv`. Aim for at least 100 GiB free before model downloads or image builds. The setup script never invokes `sudo` or installs system packages.

```bash
cd "$HOME/local-llm"
./scripts/setup-all.sh
./scripts/setup-all.sh --apply
```

The first command only reports status. `--apply` shows each command and asks `y/N` before creating a directory, installing official Cline CLI/Kanban into `~/local-llm/tools`, cloning/building official llama.cpp or llama-swap sources, or installing `llm-cli` with `uv`. A blank answer declines. It reuses installed binaries and existing source directories; it does not update existing source checkouts.

If Cline or Kanban was installed under the bundle, invoke it through its local binary directory:

```bash
"$HOME/local-llm/tools/node_modules/.bin/cline" --version
"$HOME/local-llm/tools/node_modules/.bin/kanban" --version
```

If either binary is already on `PATH`, use `command -v cline` or `command -v kanban` first. The setup script does not change shell startup files.

## 3. Use the staging CLI

When `uv tool install --editable` succeeds and `~/.local/bin` is on `PATH`:

```bash
llm-cli --help
llm-cli auth
llm-cli status
```

If `uv` cannot reach its package index, the CLI can be tested in a local virtual environment using installed build tools:

```bash
cd "$HOME/local-llm"
if test -f ./cli/pyproject.toml; then
  python3 -m venv --system-site-packages .staging-venv
  .staging-venv/bin/python -m pip install --no-index --no-build-isolation --no-deps -e ./cli
  LLM_HOME="$PWD" .staging-venv/bin/llm-cli status
else
  echo 'Bundle missing here: copy/extract local-llm first (section 1)'
fi
```

On the **current staging computer**, the bundle is at `/home/mor/Desktop/LLM_local/local-llm`; `~/local-llm` may be an empty directory. Use the staging copy directly:

```bash
cd /home/mor/Desktop/LLM_local/local-llm
LLM_HOME="$PWD" ./.staging-venv/bin/llm-cli status
```

This offline path depends on `setuptools` already being installed. `llm-cli review` currently identifies the repository you invoke it from and displays a menu; approval/revision actions are not implemented yet.

## 4. Model and gateway gates

The model command is a metadata dry run. It does **not** download weights, including when `--dry-run` is omitted:

```bash
LLM_HOME="$HOME/local-llm" "$HOME/local-llm/scripts/download-models.sh" --dry-run --core
```

The requested Devstral `IQ3_S` is not listed in the selected publisher repository, so the core check reports it as blocked. `--iq4-xs` selects the listed alternative for inspection. Exact sizes and checksums must be checked against the publisher before any weight download. Only GGUF or safetensors files are permitted.

Do **not** run `scripts/start`, `docker compose up`, or enable the systemd template yet. The current `docker/Dockerfile` is a placeholder, the Compose file names `PLACEHOLDER.gguf`, and `config/llama-swap.yaml.template` has not passed validation against an installed `llama-swap`. On the RTX host, verify `llama-server --help`, `llama-swap -h`, `llama-swap -config <rendered-file> -validate`, GPU passthrough, and Unix socket behavior before activation. Complete the checks in [TARGET_CHECKLIST.md](TARGET_CHECKLIST.md).

## 5. Cline's credential message

If Cline says “Cline provider is selected but no Cline credentials are configured,” the active profile is choosing Cline's hosted provider. For local inference, first bring up and verify the gateway, then configure a separate local profile with `cline auth --config "$HOME/local-llm/config/cline-local"`. In that wizard choose an OpenAI-compatible provider, base URL `http://127.0.0.1:8080/v1`, and an alias returned by `/v1/models`. Keep any local-only authentication placeholder confined to that profile; never enter a cloud key into the local gateway profile.

After `curl --fail http://127.0.0.1:8080/v1/models` succeeds, launch from the project directory with approval enabled:

```bash
cd /path/to/project
cline --config "$HOME/local-llm/config/cline-local" --provider openai-compatible --model devstral-agent --auto-approve false --tui
```

Run `cline --help` and `cline auth --help` on the target first: the installed version is authoritative. The setup script never changes your existing `~/.cline` profile.

## 6. What remains before daily use

Complete the GPU and runtime checks, acquire verified model weights with explicit approval, render and validate the gateway config, implement and verify the air-gapped image/socket relay or host service, then run isolation and model/tool-call smoke tests. The current staging computer has no visible NVIDIA GPU and insufficient free disk for the full model set. Cline Kanban should be started only after checking its installed `--help` for a loopback host and `--no-open` option, then verify `ss -tlnp` and `http://127.0.0.1:3484/cline`.
# llm_local
