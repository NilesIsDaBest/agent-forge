from __future__ import annotations

import html

from agent_forge.trace.schemas import Span, TraceSummary

_COLORS = {
    "architect": "#38bdf8",
    "builder": "#10b981",
    "debugger": "#f59e0b",
    "sandbox": "#a78bfa",
}


def render_html_flamegraph(spans: list[Span], summary: TraceSummary) -> str:
    total = max(summary.total_latency_ms, 1)
    offset = 0.0
    rows_html: list[str] = []
    for s in spans:
        width_pct = max(2.0, (s.latency_ms / total) * 100.0)
        left_pct = min(98.0, (offset / total) * 100.0)
        offset += s.latency_ms
        color = "#f43f5e" if s.status.lower() != "ok" else _COLORS.get(s.agent, "#38bdf8")
        label = html.escape(f"#{s.step_index} {s.agent} ({s.latency_ms} ms) — {s.detail}")
        rows_html.append(
            f'<div class="row"><div class="bar" style="margin-left:{left_pct:.2f}%;width:{width_pct:.2f}%;background:{color}" '
            f'title="{label}">{html.escape(s.agent)} · {s.latency_ms}ms</div></div>'
        )

    warnings_html = "".join(f"<li>{html.escape(w)}</li>" for w in summary.warnings) or "<li>No anomalies detected.</li>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>AgentTrace Flamegraph</title>
<style>
  body {{ background:#090d16; color:#f8fafc; font-family:system-ui,sans-serif; padding:24px; }}
  .card {{ background:#111827; border:1px solid #263244; border-radius:14px; padding:18px; margin-bottom:16px; }}
  .row {{ background:#172033; border-radius:8px; margin:6px 0; padding:3px; overflow:hidden; }}
  .bar {{ border-radius:6px; padding:6px 10px; font-size:12px; font-weight:600; color:#090d16; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
  .stats {{ display:flex; gap:20px; font-size:14px; color:#94a3b8; }}
  .stats strong {{ color:#38bdf8; }}
</style>
</head>
<body>
  <div class="card">
    <h1 style="margin:0 0 8px 0;">AgentTrace Flamegraph</h1>
    <div class="stats">
      <span>Spans: <strong>{summary.total_spans}</strong></span>
      <span>Total Latency: <strong>{summary.total_latency_ms} ms</strong></span>
      <span>Tokens: <strong>{summary.total_tokens}</strong></span>
      <span>Est. Cost: <strong>${summary.total_cost_usd:.5f}</strong></span>
      <span>Bottleneck: <strong>{html.escape(summary.bottleneck_agent)}</strong></span>
    </div>
  </div>
  <div class="card">{"".join(rows_html)}</div>
  <div class="card"><h3>Warnings</h3><ul>{warnings_html}</ul></div>
</body>
</html>
"""

