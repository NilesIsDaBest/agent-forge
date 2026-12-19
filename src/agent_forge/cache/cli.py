from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from agent_forge.cache.store import LLMCache


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="cacheproxy",
        description="Local SQLite exact + semantic LLM response cache profiler.",
    )
    parser.add_argument("--db", type=Path, default=None, help="Path to SQLite cache database.")
    parser.add_argument("--demo", action="store_true", help="Run a built-in cache hit/miss/semantic demo.")
    parser.add_argument("--out", type=Path, default=None, help="Write stats JSON to path.")
    args = parser.parse_args()

    cache = LLMCache(db_path=":memory:" if (args.demo or args.db is None) else args.db)
    try:
        events: list[tuple[str, str, str, str]] = []
        if args.demo or args.db is None:
            model = "gpt-4o-mini"
            prompts = [
                ("Explain Python GIL in one sentence.", True, 180, 0.0021),
                ("Explain Python GIL in one sentence!", False, 0, 0.0),
                ("Explain Python GIL in one clear sentence", False, 0, 0.0),
                ("How do B-trees balance inserts?", False, 0, 0.0),
            ]
            for prompt, seed, toks, cost in prompts:
                res = cache.get(model, prompt, semantic_threshold=0.75)
                if not res.hit and seed:
                    cache.put(model, prompt, "The GIL ensures only one thread executes Python bytecode at a time.", toks, cost)
                events.append((prompt, res.match_type, f"{res.similarity:.2f}", f"{res.tokens_saved}"))

        st = cache.stats()
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(st.model_dump(), indent=2), encoding="utf-8")

        console = Console()
        if events:
            table = Table(title="CacheProxy Demo Trace", show_lines=True)
            table.add_column("Prompt")
            table.add_column("Match", style="cyan")
            table.add_column("Sim", justify="right")
            table.add_column("Tokens Saved", justify="right", style="green")
            for row in events:
                table.add_row(*row)
            console.print(table)

        console.print(
            f"[bold]Entries:[/bold] {st.entries} | "
            f"[bold]Hits/Misses:[/bold] {st.total_hits}/{st.total_misses} ({st.hit_rate * 100:.1f}%) | "
            f"[bold]Tokens Saved:[/bold] {st.total_tokens_saved} | "
            f"[bold]Cost Saved:[/bold] ${st.total_cost_saved_usd:.4f}"
        )
    finally:
        cache.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

