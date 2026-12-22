from __future__ import annotations
import json, os, subprocess
from pathlib import Path
try:
    import typer
    from rich.console import Console
    from rich.table import Table
    app=typer.Typer(no_args_is_help=True); console=Console()
except ImportError:
    typer=None; console=None
    class Fallback:
        def __call__(self,*a,**k): return lambda f:f
        def command(self,*a,**k): return lambda f:f
    app=Fallback()
LLM_HOME=Path(os.environ.get("LLM_HOME",str(Path.home()/"local-llm"))).expanduser()
def repo_root():
    try: return Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],stderr=subprocess.DEVNULL,text=True).strip())
    except Exception: return Path.cwd()
def metrics():
    p=LLM_HOME/"logs/context-metrics.jsonl"
    if not p.exists(): return []
    rows=[]
    for line in p.read_text(errors="replace").splitlines()[-100:]:
        try: rows.append(json.loads(line))
        except json.JSONDecodeError: pass
    return rows
@app.command()
def auth():
    if console:
        t=Table("Provider","State","Notes")
        t.add_row("llama-swap","offline-ready","127.0.0.1; no login")
        t.add_row("Ollama","installed/unverified","local daemon")
        t.add_row("Claude Code","installed","not queried")
        t.add_row("Codex CLI","installed","not queried")
        console.print(t)
    else: print("llama-swap offline-ready; Ollama installed/unverified; Claude Code installed; Codex installed")
@app.command()
def status():
    rows=metrics(); raw=sum(r.get("raw_bytes",0) for r in rows); comp=sum(r.get("compressed_bytes",0) for r in rows); saved=sum(r.get("tokens_saved",0) for r in rows)
    print(f"LLM_HOME={LLM_HOME}\nCUDA / RTX 5080: UNVERIFIED (staging)\nContext budget: 32768 tokens\nCompression: raw={raw} compressed={comp} tokens_saved~={saved}\nActive MCP servers: local templates inactive\nIsolation: not verified (no target container)")
@app.command()
def logs():
    files=sorted((LLM_HOME/"logs").glob("*.log")) if (LLM_HOME/"logs").exists() else []
    print(files[-1].read_text(errors="replace")[-12000:] if files else "No local log files yet.")
@app.command("verify-isolation")
def verify_isolation():
    code=subprocess.call([str(LLM_HOME/"scripts/verify-network-isolation.sh")])
    if typer is not None: raise typer.Exit(code)
    raise SystemExit(code)
@app.command()
def review(action: str="status"):
    root=repo_root()
    print(f"project_repo={root}\nLLM_HOME={LLM_HOME}\nworktree_root={LLM_HOME/'worktrees'/root.name}")
    print("[a] Approve  [e] Edit/Feedback  [r] Retry/Escalate  [t] Test  [d] Discard")
def main():
    if typer is not None:
        app()
    else:
        import sys
        command=sys.argv[1] if len(sys.argv)>1 else "help"
        if command in {"help","--help","-h"}:
            print("Usage: llm-cli {auth,status,logs,verify-isolation,review}")
        elif command=="auth": auth()
        elif command=="status": status()
        elif command=="logs": logs()
        elif command=="verify-isolation": verify_isolation()
        elif command=="review": review()
        else:
            print("unknown command: "+command, file=sys.stderr); raise SystemExit(2)

if __name__=="__main__": main()

