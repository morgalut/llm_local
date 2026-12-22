#!/usr/bin/env python3
"""Deterministic local-only compressor."""
import argparse,hashlib,json,os,re,sys,time
from pathlib import Path
SECRET=[(re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"),r"\1<REDACTED>"),(re.compile(r"(?i)(api[_-]?key|token|secret|password)(\s*[:=]\s*)[^\s,;]+"),r"\1\2<REDACTED>"),(re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b"),"<REDACTED_API_KEY>")]
FAIL=re.compile(r"(?i)(fail|error|exception|traceback|assert|panic|fatal|undefined|cannot|not found|\b\w+[./][\w./-]+:\d+)")
def redact(s):
    for p,r in SECRET:s=p.sub(r,s)
    return s
def approx_tokens(s): return (len(s.encode())+3)//4 if s else 0
def prune(root):
    now=time.time(); fs=sorted((p for p in root.glob("*") if p.is_file()),key=lambda p:p.stat().st_mtime)
    for p in fs:
        if now-p.stat().st_mtime>7*86400:p.unlink(missing_ok=True)
    fs=sorted((p for p in root.glob("*") if p.is_file()),key=lambda p:p.stat().st_mtime); total=sum(p.stat().st_size for p in fs)
    for p in fs:
        if total<=256*1024*1024: break
        total-=p.stat().st_size; p.unlink(missing_ok=True)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--source",default="tool"); ap.add_argument("--client",default="local"); ap.add_argument("--max-bytes",type=int,default=24000); ap.add_argument("--spill",action="store_true"); ap.add_argument("--prune",action="store_true"); a=ap.parse_args()
    home=Path(os.environ.get("LLM_HOME",str(Path.home()/"local-llm"))); root=home/"logs/tool-outputs"; root.mkdir(parents=True,exist_ok=True); os.chmod(root,0o700); metrics=home/"logs/context-metrics.jsonl"
    if a.prune: prune(root)
    raw=sys.stdin.read(); out=[]; seen=set(); repeats=0
    for line in raw.splitlines():
        line=redact(line); key=line.strip()
        if key and key in seen and not FAIL.search(line): repeats+=1; continue
        if key: seen.add(key)
        if FAIL.search(line) or len(out)<80: out.append(line)
    if repeats: out.append(f"[compressor] omitted {repeats} repeated non-failure lines")
    comp="\n".join(out)+"\n" if out else ""
    if len(comp.encode())>a.max_bytes: comp=("\n".join(x for x in out if FAIL.search(x))+"\n[compressor] byte cap applied\n")[:a.max_bytes]
    spill=""
    if a.spill and len(raw.encode())>a.max_bytes:
        p=root/(time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+hashlib.sha256(raw.encode()).hexdigest()[:12]+".log"); p.write_text(redact(raw)); os.chmod(p,0o600); spill=str(p)
    rec={"timestamp":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"client":a.client,"source":a.source,"raw_bytes":len(raw.encode()),"compressed_bytes":len(comp.encode()),"tokens_saved":max(0,approx_tokens(raw)-approx_tokens(comp)),"spill_file":spill}
    metrics.parent.mkdir(parents=True,exist_ok=True); metrics.open("a").write(json.dumps(rec,separators=(",",":"))+"\n"); sys.stdout.write(comp)
if __name__=="__main__": main()

