from __future__ import annotations

import argparse
from pathlib import Path

from rich.console import Console
from rich.table import Table

from agent_forge.sandbox.firewall import ToolFirewall
from agent_forge.sandbox.schemas import ToolCall, ToolPolicy


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="toolsandbox",
        description="ToolSandbox: Secure LLM tool-calling firewall & replay ledger.",
    )
    parser.add_argument("--demo", action="store_true", help="Run policy firewall demo.")
    parser.add_argument("--ledger", default="tool_ledger.jsonl", help="JSONL replay ledger path.")
    args = parser.parse_args()

    policy = ToolPolicy(
        allowed_tools=["read_file", "run_tests"],
        allowed_path_prefixes=["workspace/"],
        max_calls_per_minute=20,
    )
    fw = ToolFirewall(policy=policy, ledger_path=Path(args.ledger))

    sample_calls = [
        ToolCall(call_id="c1", tool_name="read_file", arguments={"path": "workspace/app.py"}),
        ToolCall(call_id="c2", tool_name="read_file", arguments={"path": "../../etc/passwd"}),
        ToolCall(call_id="c3", tool_name="delete_db", arguments={"cmd": "DROP TABLE users"}),
        ToolCall(call_id="c4", tool_name="run_tests", arguments={"cmd": "pytest -q", "api_key": "sk-demo-1234567890abcdef"}),
    ]

    console = Console()
    table = Table(title="ToolSandbox Policy Decisions")
    table.add_column("Call ID", style="dim")
    table.add_column("Tool", style="cyan")
    table.add_column("Decision")
    table.add_column("Redacted Args")
    table.add_column("Reason")

    for call in sample_calls:
        decision, _ = fw.execute(call, handler=lambda _: "ok", dry_run=True)
        badge = "[green]ALLOW[/green]" if decision.allowed else "[red]BLOCK[/red]"
        table.add_row(
            decision.call_id,
            decision.tool_name,
            badge,
            str(decision.redacted_arguments),
            decision.reason,
        )

    console.print(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

