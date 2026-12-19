from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from agent_forge.trace.analyzer import analyze_trace
from agent_forge.trace.html_report import render_html_flamegraph
from agent_forge.trace.schemas import Span


def _demo_spans() -> list[Span]:
    return [
        Span(step_index=1, agent="architect", model="demo/architect", status="ok", latency_ms=180, prompt_tokens=320, completion_tokens=140, detail="Planned 2 files"),
        Span(step_index=2, agent="builder", model="demo/builder", status="ok", latency_ms=420, prompt_tokens=480, completion_tokens=310, detail="Wrote app.py & test_app.py"),
        Span(step_index=3, agent="sandbox", model="local", status="failed", latency_ms=910, detail="Attempt 1: exit=1"),
        Span(step_index=4, agent="debugger", model="demo/debugger", status="ok", latency_ms=340, prompt_tokens=510, completion_tokens=190, detail="Patched app.py"),
        Span(step_index=5, agent="sandbox", model="local", status="ok", latency_ms=860, detail="Attempt 2: exit=0"),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="agenttrace",
        description="AgentTrace: Multi-agent execution tracer & HTML flamegraph reporter.",
    )
    parser.add_argument("--input", help="Path to a ForgeAgent forge_report.json or traces JSON file.")
    parser.add_argument("--demo", action="store_true", help="Run demo trace analysis & HTML flamegraph.")
    parser.add_argument("--html", default="flamegraph.html", help="Output HTML flamegraph path.")
    args = parser.parse_args()

    if args.demo or not args.input:
        spans = _demo_spans()
    else:
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        span_list = raw.get("traces", raw) if isinstance(raw, dict) else raw
        spans = [Span.model_validate(s) for s in span_list]

    summary = analyze_trace(spans)
    console = Console()
    table = Table(title="AgentTrace Breakdown")
    table.add_column("Agent", style="cyan")
    table.add_column("Calls", justify="right")
    table.add_column("Failures", justify="right")
    table.add_column("Latency", justify="right")
    table.add_column("Tokens", justify="right")
    table.add_column("Est. Cost", justify="right")

    for b in summary.breakdowns:
        table.add_row(
            b.agent,
            str(b.calls),
            str(b.failures),
            f"{b.total_latency_ms} ms",
            str(b.total_tokens),
            f"${b.estimated_cost_usd:.6f}",
        )
    console.print(table)
    console.print(f"[bold cyan]Bottleneck:[/bold cyan] {summary.bottleneck_agent}  [bold]Retry Storm:[/bold] {summary.retry_storm_detected}")
    for w in summary.warnings:
        console.print(f"[yellow]Warning:[/yellow] {w}")

    Path(args.html).write_text(render_html_flamegraph(spans, summary), encoding="utf-8")
    console.print(f"[green]Flamegraph saved to[/green] {args.html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

