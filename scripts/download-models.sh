#!/usr/bin/env bash
set -Eeuo pipefail
LLM_HOME="${LLM_HOME:-$HOME/local-llm}"
MANIFEST="$LLM_HOME/config/model-manifest.json"
GROUP="" DRY_RUN=0 IQ4=0
ALIASES=()
usage(){ echo "Usage: download-models.sh [--core|--optional|--model ALIAS] [--verify-only] [--dry-run]"; }
die(){ echo "ERROR: $*" >&2; exit 2; }
while (($#)); do
  case "$1" in
    --core|--optional) GROUP="${1#--}"; shift;;
    --model) (($#>1)) || die "--model requires alias"; ALIASES+=("$2"); shift 2;;
    --verify-only) shift;;
    --dry-run) DRY_RUN=1; shift;;
    --iq4-xs) IQ4=1; shift;;
    -h|--help) usage; exit 0;;
    *) die "unknown option: $1";;
  esac
done
[[ -f "$MANIFEST" ]] || die "missing $MANIFEST"
[[ $GROUP != core ]] || ALIASES+=(devstral-agent qwen-plan gpt-oss-fast)
[[ $GROUP != optional ]] || ALIASES+=(qwen-coder gemma-long)
(("${#ALIASES[@]}")) || die "select a model group or alias"
export MANIFEST DRY_RUN IQ4 MODEL_ALIASES="$(IFS=,; echo "${ALIASES[*]}")"
python3 - <<'PY'
import fnmatch,json,os,re,urllib.request
m=json.load(open(os.environ["MANIFEST"]))
blocked=[]
for a in os.environ["MODEL_ALIASES"].split(","):
    if a not in m["models"]: raise SystemExit("unknown model alias: "+a)
    if a in {"kimi-k3.1-pro","deepseek-v4.1-flash","glm-5.3","mistral-5-flash","minimax-m3.1-flash"}: raise SystemExit("REFUSED server-class model: "+a)
    if a in {"muse-glimmer-1.5","qwen4-35b-a3b"}: print("WARNING: RAM/offload may be substantial")
    s=m["models"][a]; repo=s.get("repo",""); print("["+a+"] repo="+(repo or "UNRESOLVED"))
    if a=="devstral-agent" and os.environ["IQ4"]!="1":
        print("  BLOCKED: requested IQ3_S is not listed in the publisher repository; --iq4-xs selects the verified alternative")
        blocked.append(a)
    files=None
    if repo:
        try:
            q=urllib.request.Request("https://huggingface.co/api/models/"+repo,headers={"User-Agent":"local-llm-staging-metadata/1"})
            with urllib.request.urlopen(q,timeout=8) as r: files=json.load(r).get("siblings",[])
        except Exception as e: print("  NOTE: live metadata unavailable: "+type(e).__name__)
    else:
        print("  NOTE: trusted publisher selection required")
        blocked.append(a)
    names=[x.get("rfilename","") for x in files or []]
    exact=s.get("files",[]); pats=s.get("alternate_patterns",[]) if a=="devstral-agent" and os.environ["IQ4"]=="1" else s.get("file_patterns",[])
    matches=[n for n in names if (n in exact if exact else any(fnmatch.fnmatch(n,p) for p in pats)) and n.lower().endswith((".gguf",".safetensors"))]
    if files is not None and not matches:
        print("  STATUS: no exact allowed filename matched")
        blocked.append(a)
    if not matches: matches=exact or pats
    for n in matches:
        meta=next((x for x in files or [] if x.get("rfilename")==n),{}); lfs=meta.get("lfs") or {}
        print("  file="+n+" size="+str(meta.get("size") or lfs.get("size") or s.get("size_bytes_approx") or "unknown")+" sha256="+str(lfs.get("sha256") or s.get("sha256") or "unknown"))
        if re.search(r".(pt|bin|pkl|pickle)$",n,re.I): raise SystemExit("REFUSED unsafe file")
    if a=="qwen-plan": print("  policy=text-only; mmproj excluded")
    print("  DRY-RUN: no weight bytes downloaded" if os.environ["DRY_RUN"]=="1" else "  DOWNLOAD DEFERRED: explicit approval required")
if blocked: raise SystemExit("BLOCKED unresolved aliases: "+", ".join(sorted(set(blocked))))
PY

