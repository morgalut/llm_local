#!/usr/bin/env python3
"""Inspect and prepare the local stack. Every state change needs an interactive yes."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def run(argv: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(argv), flush=True)
    subprocess.run(argv, cwd=cwd, check=True)


def confirm(label: str, argv: list[str] | None = None) -> bool:
    if argv:
        print("Proposed:", " ".join(argv))
    try:
        answer = input(f"{label} [y/N]: ").strip().lower()
    except EOFError:
        return False
    return answer in {"y", "yes"}


def version(binary: str, flag: str = "--version") -> str:
    path = shutil.which(binary)
    if not path:
        return "MISSING"
    try:
        p = subprocess.run([path, flag], capture_output=True, text=True, timeout=5)
        line = (p.stdout or p.stderr).splitlines()
        return f"{path} | {line[0][:120] if line else 'version unknown'}"
    except (OSError, subprocess.TimeoutExpired):
        return f"{path} | version unavailable"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="offer each change with an individual confirmation")
    args = parser.parse_args()
    home = Path(os.environ.get("LLM_HOME", str(Path.home() / "local-llm"))).expanduser().resolve()
    bundle = Path(__file__).resolve().parent.parent
    print(f"LLM_HOME={home}\nBUNDLE={bundle}")
    if home != bundle:
        print("BLOCKED: run from the copy located at LLM_HOME, or set LLM_HOME to this bundle.")
        return 2

    for binary, flag in [("nvidia-smi", "--version"), ("nvcc", "--version"),
                         ("llama-server", "--help"), ("llama-swap", "-h"),
                         ("cline", "--version"), ("kanban", "--version"),
                         ("docker", "--version"), ("nvidia-ctk", "--version"),
                         ("socat", "-V"), ("uv", "--version")]:
        print(f"{binary:15} {version(binary, flag)}")
    cline_settings = Path.home() / ".cline/data/settings/providers.json"
    if cline_settings.is_file():
        try:
            active = json.loads(cline_settings.read_text()).get("lastUsedProvider")
            print(f"Existing Cline active provider: {active or 'unknown'} (credentials withheld)")
            if active == "cline":
                print("Cline native tasks need Cline credentials. Use the isolated local profile after the gateway is healthy.")
        except (OSError, ValueError):
            print("Existing Cline provider settings are unreadable; no changes made.")
    usage = shutil.disk_usage(home)
    print(f"Disk free: {usage.free // 1024**3} GiB")
    if not shutil.which("nvidia-smi"):
        print("UNVERIFIED — MUST RUN ON RTX 5080 HOST: GPU, CUDA, VRAM, Docker GPU access")
    if not args.apply:
        print("Audit only. Use --apply to review each proposed action.")
        return 0

    if usage.free < 100 * 1024**3:
        print("BLOCKED: less than 100 GiB free; model and image installation deferred.")
    for name in ("models", "config", "logs", "logs/tool-outputs", "scripts", "docker", "run", "cli", "worktrees", "src"):
        path = home / name
        if not path.exists() and confirm(f"Create {path}?"):
            path.mkdir(parents=True)
        if name == "logs/tool-outputs" and path.is_dir():
            if path.stat().st_mode & 0o077 and confirm(f"Set owner-only permissions on {path}?"):
                path.chmod(0o700)

    # Keep npm's global prefix and existing Cline profile untouched.
    npm = shutil.which("npm")
    if npm and not shutil.which("cline"):
        argv = [npm, "install", "--prefix", str(home / "tools"), "cline"]
        if confirm("Install official Cline CLI in LLM_HOME?", argv):
            run(argv)
    if npm and not shutil.which("kanban"):
        argv = [npm, "install", "--prefix", str(home / "tools"), "kanban"]
        if confirm("Install official Cline Kanban in LLM_HOME?", argv):
            run(argv)
    print(f"Local Cline binaries (if installed): {home / 'tools/node_modules/.bin'}")
    if shutil.which("cline"):
        print(f"Local-only Cline profile directory: {home / 'config/cline-local'}")
        print("After gateway health succeeds: cline auth --config <local-profile-dir> (choose OpenAI-compatible, 127.0.0.1:8080/v1, and a configured alias).")
        print("Then launch with: cline --config <local-profile-dir> --provider openai-compatible --model <alias> --auto-approve false --tui")

    git = shutil.which("git")
    cmake = shutil.which("cmake")
    llama_src = home / "src/llama.cpp"
    if git and cmake and shutil.which("nvcc") and not shutil.which("llama-server"):
        if not llama_src.exists():
            argv = [git, "clone", "https://github.com/ggml-org/llama.cpp.git", str(llama_src)]
            if confirm("Clone official llama.cpp?", argv):
                run(argv)
        if llama_src.is_dir():
            origin = subprocess.run([git, "-C", str(llama_src), "remote", "get-url", "origin"], capture_output=True, text=True)
            if origin.returncode or origin.stdout.strip() != "https://github.com/ggml-org/llama.cpp.git":
                print("BLOCKED: existing llama.cpp source has a different origin.")
                return 2
            argv = [cmake, "-S", str(llama_src), "-B", str(llama_src / "build"), "-DGGML_CUDA=ON"]
            if confirm("Configure local CUDA build?", argv):
                run(argv)
                build = [cmake, "--build", str(llama_src / "build"), "--config", "Release", "--target", "llama-server", "-j", "2"]
                if confirm("Build llama-server?", build):
                    run(build)
    else:
        print("llama.cpp build deferred: requires git, cmake, nvcc and target GPU verification.")

    swap_src = home / "src/llama-swap"
    if git and shutil.which("make") and not shutil.which("llama-swap"):
        if not swap_src.exists():
            argv = [git, "clone", "https://github.com/mostlygeek/llama-swap.git", str(swap_src)]
            if confirm("Clone official llama-swap?", argv):
                run(argv)
        if swap_src.is_dir():
            origin = subprocess.run([git, "-C", str(swap_src), "remote", "get-url", "origin"], capture_output=True, text=True)
            if origin.returncode or origin.stdout.strip() != "https://github.com/mostlygeek/llama-swap.git":
                print("BLOCKED: existing llama-swap source has a different origin.")
                return 2
            argv = ["make"]
            if confirm("Build llama-swap?", argv):
                run(argv, cwd=swap_src)

    uv = shutil.which("uv")
    if uv and (home / "cli/pyproject.toml").is_file():
        argv = [uv, "tool", "install", "--editable", str(home / "cli")]
        if confirm("Install llm-cli as a user tool?", argv):
            run(argv)

    print("Gateway activation is gated on verified model files, binary --help flags, and llama-swap -validate.")
    print("Docker build/start is gated on replacing the current placeholder Dockerfile and verifying GPU socket IPC.")
    print("No models, system packages, background services, shell files, or existing cloud profiles were changed automatically.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
