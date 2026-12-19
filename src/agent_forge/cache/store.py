from __future__ import annotations

import hashlib
import re
import sqlite3
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def normalize_prompt(prompt: str) -> str:
    return " ".join(_TOKEN_RE.findall(prompt.lower()))


def prompt_hash(model: str, prompt: str) -> str:
    key = f"{model.strip().lower()}::{normalize_prompt(prompt)}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _jaccard(a: str, b: str) -> float:
    sa = set(normalize_prompt(a).split())
    sb = set(normalize_prompt(b).split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


class CacheResult(BaseModel):
    hit: bool
    match_type: Literal["exact", "semantic", "miss"]
    response: str | None = None
    tokens_saved: int = 0
    cost_saved_usd: float = 0.0
    similarity: float = 0.0


class CacheStats(BaseModel):
    entries: int
    total_hits: int
    total_misses: int
    hit_rate: float
    total_tokens_saved: int
    total_cost_saved_usd: float


class LLMCache:
    def __init__(self, db_path: Path | str = ":memory:", ttl_seconds: int = 86400) -> None:
        self.db_path = str(db_path)
        self.ttl_seconds = ttl_seconds
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS entries (
                cache_key TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                prompt TEXT NOT NULL,
                response TEXT NOT NULL,
                tokens INTEGER NOT NULL,
                cost_usd REAL NOT NULL,
                created_at REAL NOT NULL,
                hits INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value REAL NOT NULL
            );
            INSERT OR IGNORE INTO meta (key, value) VALUES ('hits', 0);
            INSERT OR IGNORE INTO meta (key, value) VALUES ('misses', 0);
            INSERT OR IGNORE INTO meta (key, value) VALUES ('tokens_saved', 0);
            INSERT OR IGNORE INTO meta (key, value) VALUES ('cost_saved_usd', 0);
            """
        )
        self.conn.commit()

    def _bump(self, key: str, delta: float) -> None:
        self.conn.execute("UPDATE meta SET value = value + ? WHERE key = ?", (delta, key))

    def put(
        self,
        model: str,
        prompt: str,
        response: str,
        tokens: int,
        cost_usd: float = 0.0,
        now: float | None = None,
    ) -> str:
        ts = time.time() if now is None else now
        key = prompt_hash(model, prompt)
        self.conn.execute(
            """
            INSERT INTO entries (cache_key, model, prompt, response, tokens, cost_usd, created_at, hits)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            ON CONFLICT(cache_key) DO UPDATE SET
                response=excluded.response,
                tokens=excluded.tokens,
                cost_usd=excluded.cost_usd,
                created_at=excluded.created_at
            """,
            (key, model, prompt, response, tokens, cost_usd, ts),
        )
        self.conn.commit()
        return key

    def get(
        self,
        model: str,
        prompt: str,
        semantic_threshold: float = 0.8,
        now: float | None = None,
    ) -> CacheResult:
        ts = time.time() if now is None else now
        cutoff = ts - self.ttl_seconds
        key = prompt_hash(model, prompt)

        row = self.conn.execute(
            "SELECT cache_key, response, tokens, cost_usd, created_at FROM entries WHERE cache_key = ?",
            (key,),
        ).fetchone()
        if row and row["created_at"] >= cutoff:
            self.conn.execute("UPDATE entries SET hits = hits + 1 WHERE cache_key = ?", (key,))
            self._bump("hits", 1)
            self._bump("tokens_saved", row["tokens"])
            self._bump("cost_saved_usd", row["cost_usd"])
            self.conn.commit()
            return CacheResult(
                hit=True,
                match_type="exact",
                response=row["response"],
                tokens_saved=row["tokens"],
                cost_saved_usd=row["cost_usd"],
                similarity=1.0,
            )

        # Fallback: fuzzy-semantic token overlap within same model
        candidates = self.conn.execute(
            "SELECT cache_key, prompt, response, tokens, cost_usd FROM entries WHERE model = ? AND created_at >= ?",
            (model, cutoff),
        ).fetchall()
        best_row = None
        best_sim = 0.0
        for cand in candidates:
            sim = _jaccard(prompt, cand["prompt"])
            if sim >= semantic_threshold and sim > best_sim:
                best_sim = sim
                best_row = cand

        if best_row is not None:
            self.conn.execute("UPDATE entries SET hits = hits + 1 WHERE cache_key = ?", (best_row["cache_key"],))
            self._bump("hits", 1)
            self._bump("tokens_saved", best_row["tokens"])
            self._bump("cost_saved_usd", best_row["cost_usd"])
            self.conn.commit()
            return CacheResult(
                hit=True,
                match_type="semantic",
                response=best_row["response"],
                tokens_saved=best_row["tokens"],
                cost_saved_usd=best_row["cost_usd"],
                similarity=round(best_sim, 3),
            )

        self._bump("misses", 1)
        self.conn.commit()
        return CacheResult(hit=False, match_type="miss")

    def stats(self) -> CacheStats:
        entry_count = self.conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
        meta = {r["key"]: r["value"] for r in self.conn.execute("SELECT key, value FROM meta").fetchall()}
        hits = int(meta.get("hits", 0))
        misses = int(meta.get("misses", 0))
        total = hits + misses
        return CacheStats(
            entries=entry_count,
            total_hits=hits,
            total_misses=misses,
            hit_rate=round(hits / total, 4) if total else 0.0,
            total_tokens_saved=int(meta.get("tokens_saved", 0)),
            total_cost_saved_usd=round(float(meta.get("cost_saved_usd", 0.0)), 6),
        )

    def close(self) -> None:
        self.conn.close()

