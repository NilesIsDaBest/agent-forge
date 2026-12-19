from __future__ import annotations

from pydantic import BaseModel, Field


class Span(BaseModel):
    step_index: int
    agent: str
    model: str = "unknown"
    status: str = "ok"
    latency_ms: int
    prompt_tokens: int = 0
    completion_tokens: int = 0
    detail: str = ""


class AgentBreakdown(BaseModel):
    agent: str
    calls: int
    failures: int
    total_latency_ms: int
    total_tokens: int
    estimated_cost_usd: float


class TraceSummary(BaseModel):
    total_spans: int
    total_latency_ms: int
    total_tokens: int
    total_cost_usd: float
    failure_count: int
    retry_storm_detected: bool
    bottleneck_agent: str
    breakdowns: list[AgentBreakdown] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

