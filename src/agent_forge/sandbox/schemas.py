from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class ToolPolicy(BaseModel):
    allowed_tools: list[str] = Field(default_factory=list)
    blocked_patterns: list[str] = Field(
        default_factory=lambda: ["rm -rf", "drop table", "../", "..\\", "curl ", "wget ", "powershell -enc"]
    )
    allowed_path_prefixes: list[str] = Field(default_factory=list)
    max_calls_per_minute: int = 30


class ToolCall(BaseModel):
    call_id: str
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolDecision(BaseModel):
    call_id: str
    tool_name: str
    allowed: bool
    reason: str
    redacted_arguments: dict[str, Any] = Field(default_factory=dict)


class LedgerEntry(BaseModel):
    timestamp: float
    call_id: str
    tool_name: str
    allowed: bool
    reason: str
    redacted_arguments: dict[str, Any]
    result_preview: str = ""

