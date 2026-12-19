from __future__ import annotations

from agent_forge.trace.analyzer import analyze_trace
from agent_forge.trace.html_report import render_html_flamegraph
from agent_forge.trace.schemas import Span


def test_analyze_detects_bottleneck_and_retry_storm() -> None:
    spans = [
        Span(step_index=1, agent="architect", latency_ms=100, prompt_tokens=100, completion_tokens=50),
        Span(step_index=2, agent="sandbox", status="failed", latency_ms=900),
        Span(step_index=3, agent="sandbox", status="failed", latency_ms=850),
        Span(step_index=4, agent="sandbox", status="failed", latency_ms=800),
    ]
    summary = analyze_trace(spans, retry_storm_threshold=3)
    assert summary.bottleneck_agent == "sandbox"
    assert summary.retry_storm_detected is True
    assert summary.failure_count == 3
    assert any("Retry storm" in w for w in summary.warnings)


def test_html_flamegraph_renders_and_escapes_content() -> None:
    spans = [Span(step_index=1, agent="builder", latency_ms=250, detail="<script>bad</script>")]
    summary = analyze_trace(spans)
    html_out = render_html_flamegraph(spans, summary)
    assert "AgentTrace Flamegraph" in html_out
    assert "<script>bad</script>" not in html_out
    assert "&lt;script&gt;bad&lt;/script&gt;" in html_out

