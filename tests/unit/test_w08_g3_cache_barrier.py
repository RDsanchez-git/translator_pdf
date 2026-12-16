"""W08-3: G3 must never access prompt_hash-only legacy cache by default.

Synthetic, offline witnesses. The full versioned cache/replay contract is still
OPEN; this test preserves the direct provider factory opt-out barrier.
"""
from __future__ import annotations

import pytest

@pytest.mark.unit
@pytest.mark.asyncio
async def test_no_cache_factory_keeps_required_provider_wrappers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from apps.bootstrap import provider_stack_factory as factory
    from apps.llm_workers.circuit_breaker_provider import CircuitBreakerProvider

    class _NeverCreateLegacyCache:
        def __init__(self, *args: object, **kwargs: object) -> None:
            raise AssertionError("W08-3_G3_LEGACY_CACHE_FORBIDDEN")

    class _FakeProvider:
        def __init__(self, api_key: str, dialect: object) -> None:
            assert api_key == "synthetic-no-network-key"

        async def translate(self, envelope: object) -> object:
            raise AssertionError("W08-3_NO_PROVIDER_EGRESS_IN_TEST")

    monkeypatch.setattr(factory, "CachedLLMProvider", _NeverCreateLegacyCache)
    monkeypatch.setattr(factory, "GroqProvider", _FakeProvider)
    provider = await factory.build_provider_stack(
        api_key="synthetic-no-network-key", cache_db_path=None,
    )
    assert isinstance(provider, CircuitBreakerProvider)
