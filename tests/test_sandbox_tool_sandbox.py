from __future__ import annotations

from pathlib import Path

from agent_forge.sandbox.firewall import ToolFirewall
from agent_forge.sandbox.redact import redact_secrets
from agent_forge.sandbox.schemas import ToolCall, ToolPolicy


def test_secret_redaction_strips_keys_and_tokens() -> None:
    payload = {
        "api_key": "super-secret-value",
        "note": "using sk-abc1234567890xyz and password=mysecretpassword",
    }
    clean = redact_secrets(payload)
    assert clean["api_key"] == "[REDACTED]"
    assert "sk-abc" not in clean["note"]
    assert "mysecretpassword" not in clean["note"]


def test_firewall_blocks_disallowed_tool_traversal_and_rate_limit(tmp_path: Path) -> None:
    policy = ToolPolicy(
        allowed_tools=["read_file"],
        allowed_path_prefixes=["workspace/"],
        max_calls_per_minute=2,
    )
    fw = ToolFirewall(policy=policy, ledger_path=tmp_path / "ledger.jsonl")

    d1, r1 = fw.execute(ToolCall(call_id="1", tool_name="read_file", arguments={"path": "workspace/a.py"}), lambda _: "ok")
    assert d1.allowed is True and r1 == "ok"

    d2, r2 = fw.execute(ToolCall(call_id="2", tool_name="shell", arguments={"cmd": "rm -rf /"}), lambda _: "bad")
    assert d2.allowed is False and r2 is None

    d3, r3 = fw.execute(ToolCall(call_id="3", tool_name="read_file", arguments={"path": "../secret.txt"}), lambda _: "bad")
    assert d3.allowed is False and r3 is None

    d4, _ = fw.execute(ToolCall(call_id="4", tool_name="read_file", arguments={"path": "workspace/b.py"}), lambda _: "ok")
    assert d4.allowed is True

    d5, _ = fw.execute(ToolCall(call_id="5", tool_name="read_file", arguments={"path": "workspace/c.py"}), lambda _: "ok")
    assert d5.allowed is False and "Rate limit" in d5.reason
    assert (tmp_path / "ledger.jsonl").exists()

