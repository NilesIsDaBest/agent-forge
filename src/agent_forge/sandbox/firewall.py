from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable

from agent_forge.sandbox.redact import redact_secrets
from agent_forge.sandbox.schemas import LedgerEntry, ToolCall, ToolDecision, ToolPolicy


class ToolFirewall:
    """Enforces allowlists, dangerous-arg blocking, rate limits, redaction, and replay logging."""

    def __init__(self, policy: ToolPolicy, ledger_path: Path | None = None) -> None:
        self.policy = policy
        self.ledger_path = ledger_path
        self._call_times: deque[float] = deque()
        self.ledger: list[LedgerEntry] = []

    def evaluate(self, call: ToolCall, now: float | None = None) -> ToolDecision:
        ts = time.time() if now is None else now
        redacted = redact_secrets(call.arguments)

        # 1. Rate limit window (60s)
        while self._call_times and ts - self._call_times[0] >= 60.0:
            self._call_times.popleft()
        if len(self._call_times) >= self.policy.max_calls_per_minute:
            return ToolDecision(
                call_id=call.call_id,
                tool_name=call.tool_name,
                allowed=False,
                reason=f"Rate limit exceeded ({self.policy.max_calls_per_minute}/min).",
                redacted_arguments=redacted,
            )

        # 2. Tool allowlist
        if self.policy.allowed_tools and call.tool_name not in self.policy.allowed_tools:
            return ToolDecision(
                call_id=call.call_id,
                tool_name=call.tool_name,
                allowed=False,
                reason=f"Tool '{call.tool_name}' is not in allowed_tools.",
                redacted_arguments=redacted,
            )

        # 3. Dangerous argument pattern check
        serialized = json.dumps(call.arguments).lower()
        for pat in self.policy.blocked_patterns:
            if pat.lower() in serialized:
                return ToolDecision(
                    call_id=call.call_id,
                    tool_name=call.tool_name,
                    allowed=False,
                    reason=f"Blocked dangerous pattern '{pat}' in arguments.",
                    redacted_arguments=redacted,
                )

        # 4. Path prefix allowlist (if specified)
        if self.policy.allowed_path_prefixes and "path" in call.arguments:
            raw_path = str(call.arguments["path"]).replace("\\", "/")
            if not any(raw_path.startswith(prefix.replace("\\", "/")) for prefix in self.policy.allowed_path_prefixes):
                return ToolDecision(
                    call_id=call.call_id,
                    tool_name=call.tool_name,
                    allowed=False,
                    reason=f"Path '{raw_path}' outside allowed prefixes.",
                    redacted_arguments=redacted,
                )

        self._call_times.append(ts)
        return ToolDecision(
            call_id=call.call_id,
            tool_name=call.tool_name,
            allowed=True,
            reason="Policy checks passed.",
            redacted_arguments=redacted,
        )

    def execute(
        self,
        call: ToolCall,
        handler: Callable[[dict[str, Any]], Any],
        dry_run: bool = False,
    ) -> tuple[ToolDecision, Any]:
        decision = self.evaluate(call)
        result: Any = None
        preview = ""
        if decision.allowed and not dry_run:
            result = handler(call.arguments)
            preview = str(redact_secrets(str(result)))[:160]
        elif decision.allowed and dry_run:
            preview = "[DRY_RUN]"

        entry = LedgerEntry(
            timestamp=time.time(),
            call_id=call.call_id,
            tool_name=call.tool_name,
            allowed=decision.allowed,
            reason=decision.reason,
            redacted_arguments=decision.redacted_arguments,
            result_preview=preview,
        )
        self.ledger.append(entry)
        if self.ledger_path:
            with self.ledger_path.open("a", encoding="utf-8") as fh:
                fh.write(entry.model_dump_json() + "\n")
        return decision, result

