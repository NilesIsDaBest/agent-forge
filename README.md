# agent-forge

Unified AI coding agent suite: build, sandbox, cache, and trace.

## Included Tools
| Command | Module | Merged From |
| --- | --- | --- |
| `agentforge forge` | `agent_forge.forge` | `forge-agent` |
| `agentforge sandbox` | `agent_forge.sandbox` | `tool-sandbox` |
| `agentforge trace` | `agent_forge.trace` | `agent-trace` |
| `agentforge cache` | `agent_forge.cache` | `cache-proxy` |

## Quick Start
```bash
pip install -e .
agentforge --help
agentforge forge --demo
pytest -v
```
