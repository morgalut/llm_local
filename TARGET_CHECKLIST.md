# Local LLM target checklist

## Verified on staging

- [x] Portable workspace layout and git ignore rules
- [x] No model weights downloaded
- [x] Deterministic compressor runs without cloud calls
- [x] Secret-redacted spill directory is owner-only (`0700`)
- [x] `llm-cli` package compiles and keeps target repositories separate from `LLM_HOME`
- [x] Existing shell, systemd, firewall, cloud MCP, and Claude/Cline profiles remain unmodified

## Deferred — must run on RTX 5080 host

- [ ] Ubuntu version, NVIDIA driver, CUDA, RTX 5080 VRAM and temperature
- [ ] CUDA `llama.cpp`, Devstral PR 17945 compatibility, and Flash Attention flag
- [ ] Exact live model metadata/checksums
- [ ] `llama-swap` schema and Unix-socket behavior
- [ ] NVIDIA Container Toolkit / Compose GPU passthrough
- [ ] Docker `network_mode: none` runtime and namespace egress audit
- [ ] Host-mode systemd service rendering/enabling
- [ ] Gateway health, hot swap, VRAM ceiling, and 32K context smoke tests
- [ ] Cline CLI/Kanban installation and verified local MCP schema
- [ ] Claude Code local-profile launch and hook behavior

