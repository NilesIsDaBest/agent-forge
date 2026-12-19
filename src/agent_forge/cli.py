from __future__ import annotations

import importlib
import sys

SUBCOMMANDS: dict[str, str] = {
    "forge": "agent_forge.forge.cli",
    "sandbox": "agent_forge.sandbox.cli",
    "trace": "agent_forge.trace.cli",
    "cache": "agent_forge.cache.cli",
}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("agent-forge — Unified AI coding agent suite: build, sandbox, cache, and trace.")
        print("\nUsage:")
        for line in [
            f"  agentforge forge      -> from forge-agent",
            f"  agentforge sandbox    -> from tool-sandbox",
            f"  agentforge trace      -> from agent-trace",
            f"  agentforge cache      -> from cache-proxy",
        ]:
            print(line)
        print(f"\nRun `agentforge <subcommand> --help` for subcommand flags.")
        return 0

    sub = sys.argv[1]
    if sub not in SUBCOMMANDS:
        print(f"Unknown subcommand: {sub}. Available: {', '.join(SUBCOMMANDS)}")
        return 2

    mod = importlib.import_module(SUBCOMMANDS[sub])
    sys.argv = [f"agentforge {sub}", *sys.argv[2:]]
    result = mod.main()
    return int(result) if isinstance(result, int) else 0


if __name__ == "__main__":
    raise SystemExit(main())
