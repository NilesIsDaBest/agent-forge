from __future__ import annotations

from agent_forge.trace.schemas import AgentBreakdown, Span, TraceSummary

DEFAULT_COST_PER_1K_INPUT = 0.0005
DEFAULT_COST_PER_1K_OUTPUT = 0.0015


def analyze_trace(
    spans: list[Span],
    input_cost_per_1k: float = DEFAULT_COST_PER_1K_INPUT,
    output_cost_per_1k: float = DEFAULT_COST_PER_1K_OUTPUT,
    retry_storm_threshold: int = 3,
) -> TraceSummary:
    if not spans:
        return TraceSummary(
            total_spans=0,
            total_latency_ms=0,
            total_tokens=0,
            total_cost_usd=0.0,
            failure_count=0,
            retry_storm_detected=False,
            bottleneck_agent="none",
        )

    by_agent: dict[str, list[Span]] = {}
    for s in spans:
        by_agent.setdefault(s.agent, []).append(s)

    breakdowns: list[AgentBreakdown] = []
    warnings: list[str] = []
    total_failures = 0
    retry_storm = False

    for agent, group in by_agent.items():
        failures = sum(1 for s in group if s.status.lower() != "ok")
        total_failures += failures
        lat = sum(s.latency_ms for s in group)
        p_tok = sum(s.prompt_tokens for s in group)
        c_tok = sum(s.completion_tokens for s in group)
        cost = (p_tok / 1000.0) * input_cost_per_1k + (c_tok / 1000.0) * output_cost_per_1k
        breakdowns.append(
            AgentBreakdown(
                agent=agent,
                calls=len(group),
                failures=failures,
                total_latency_ms=lat,
                total_tokens=p_tok + c_tok,
                estimated_cost_usd=round(cost, 6),
            )
        )
        if failures >= retry_storm_threshold:
            retry_storm = True
            warnings.append(f"Retry storm detected in '{agent}' ({failures} failed spans).")

    breakdowns.sort(key=lambda b: b.total_latency_ms, reverse=True)
    bottleneck = breakdowns[0].agent
    total_lat = sum(s.latency_ms for s in spans)
    total_tok = sum(s.prompt_tokens + s.completion_tokens for s in spans)
    total_cost = round(sum(b.estimated_cost_usd for b in breakdowns), 6)

    if total_lat > 0 and breakdowns[0].total_latency_ms / total_lat > 0.6:
        pct = (breakdowns[0].total_latency_ms / total_lat) * 100
        warnings.append(f"Latency bottleneck: '{bottleneck}' accounts for {pct:.1f}% of total runtime.")

    return TraceSummary(
        total_spans=len(spans),
        total_latency_ms=total_lat,
        total_tokens=total_tok,
        total_cost_usd=total_cost,
        failure_count=total_failures,
        retry_storm_detected=retry_storm,
        bottleneck_agent=bottleneck,
        breakdowns=breakdowns,
        warnings=warnings,
    )

