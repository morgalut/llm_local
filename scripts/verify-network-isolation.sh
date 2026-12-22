#!/usr/bin/env bash
set -Eeuo pipefail
NAME="${LLM_CONTAINER:-llama-inference}"
CAPTURE=0
[[ ${1:-} == --with-capture ]] && CAPTURE=1
if [[ ${1:-} == --self-test ]]; then
  echo "FAIL synthetic violation: NetworkMode=bridge"
  exit 1
fi
command -v docker >/dev/null || { echo "FAIL docker missing"; exit 1; }
pid=$(docker inspect -f '{{.State.Pid}}' "$NAME" 2>/dev/null || true)
[[ -n "$pid" && "$pid" != 0 ]] || { echo "FAIL container not running: $NAME"; exit 1; }
fail=0
row(){ printf '%-32s %s\n' "$1" "$2"; [[ $2 == PASS ]] || fail=1; }
mode=$(docker inspect -f '{{.HostConfig.NetworkMode}}' "$NAME"); [[ $mode == none ]] && row "NetworkMode none" PASS || row "NetworkMode none" FAIL
ro=$(docker inspect -f '{{.HostConfig.ReadonlyRootfs}}' "$NAME"); [[ $ro == true ]] && row "readonly rootfs" PASS || row "readonly rootfs" FAIL
caps=$(docker inspect -f '{{json .HostConfig.CapDrop}}' "$NAME"); [[ $caps == *ALL* ]] && row "cap_drop ALL" PASS || row "cap_drop ALL" FAIL
sec=$(docker inspect -f '{{json .HostConfig.SecurityOpt}}' "$NAME"); [[ $sec == *no-new-privileges:true* ]] && row "no-new-privileges" PASS || row "no-new-privileges" FAIL
mounts=$(docker inspect -f '{{range .Mounts}}{{.Destination}} RW={{.RW}} {{end}}' "$NAME"); [[ $mounts != *'/models RW=true'* && $mounts != *'/config RW=true'* ]] && row "model/config mounts ro" PASS || row "model/config mounts ro" FAIL
dev=$(cat "/proc/$pid/net/dev"); if [[ "$dev" =~ lo: && ! "$dev" =~ (eth|wlan|ens|enp|veth) ]]; then row "namespace lo only" PASS; else row "namespace lo only" FAIL; fi
route=$(cat "/proc/$pid/net/route"); [[ "$route" != *00000000* ]] && row "no default route" PASS || row "no default route" FAIL
probe(){ nsenter -t "$pid" -n timeout 2 "@" >/dev/null 2>&1; }
if probe getent hosts huggingface.co; then row "DNS egress blocked" FAIL; else row "DNS egress blocked" PASS; fi
if probe bash -c 'exec 3<>/dev/tcp/1.1.1.1/443'; then row "TCP 1.1.1.1:443 blocked" FAIL; else row "TCP 1.1.1.1:443 blocked" PASS; fi
if probe bash -c 'exec 3<>/dev/tcp/8.8.8.8/53'; then row "TCP 8.8.8.8:53 blocked" FAIL; else row "TCP 8.8.8.8:53 blocked" PASS; fi
if probe python3 -c 'import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.sendto(b"x",("8.8.8.8",53))'; then row "UDP egress blocked" FAIL; else row "UDP egress blocked" PASS; fi
listeners=$(ss -H -ltn 2>/dev/null || true)
if awk '$4 ~ /(^|:)(8080|3484)$/ && $4 !~ /^127\\.0\\.0\\.1:/ && $4 !~ /^\\[::1\\]:/ {bad=1} END{exit bad}' <<<"$listeners"; then row "8080/3484 loopback-only" PASS; else row "8080/3484 loopback-only" FAIL; fi
if ((CAPTURE)); then
  echo "INFO: --with-capture requested; tcpdump capture requires explicit target-host sudo approval and is not run by this staging check."
fi
echo "result=$([[ $fail == 0 ]] && echo PASS || echo FAIL)"; exit "$fail"

