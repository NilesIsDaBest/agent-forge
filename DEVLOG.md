# Devlog — agent-forge

## 2026-12-19 — v0.1.0
- Consolidated `forge-agent`, `tool-sandbox`, `agent-trace`, `cache-proxy` into a single unified package `agent-forge` with CLI `agentforge`.
- Namespaced each module under `agent_forge.*` to avoid import collisions with standalone installs.
- Migrated all unit tests into a combined `tests/` suite.
