from __future__ import annotations

from agent_forge.cache.store import LLMCache


def test_exact_semantic_and_ttl_expiry() -> None:
    cache = LLMCache(db_path=":memory:", ttl_seconds=60)
    try:
        cache.put(
            model="demo-model",
            prompt="Summarize REST vs GraphQL briefly",
            response="REST uses resource endpoints; GraphQL uses a typed query schema.",
            tokens=120,
            cost_usd=0.004,
            now=1000.0,
        )

        exact = cache.get("demo-model", "summarize rest vs graphql briefly!", now=1010.0)
        assert exact.hit is True
        assert exact.match_type == "exact"
        assert exact.tokens_saved == 120

        sem = cache.get("demo-model", "Summarize REST vs GraphQL very briefly", semantic_threshold=0.75, now=1020.0)
        assert sem.hit is True
        assert sem.match_type == "semantic"

        expired = cache.get("demo-model", "Summarize REST vs GraphQL briefly", now=1200.0)
        assert expired.hit is False
        assert expired.match_type == "miss"

        st = cache.stats()
        assert st.total_hits == 2
        assert st.total_misses == 1
        assert st.total_tokens_saved == 240
    finally:
        cache.close()

