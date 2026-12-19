"""AgentTrace: Multi-agent execution tracer, cost profiler, and HTML flamegraph reporter."""

from agent_forge.trace.analyzer import analyze_trace
from agent_forge.trace.html_report import render_html_flamegraph

__all__ = ["analyze_trace", "render_html_flamegraph"]

