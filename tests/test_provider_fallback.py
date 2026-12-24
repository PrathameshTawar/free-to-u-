"""Fallback planner provider when primary fails or rate-limits (#137)."""

import asyncio

import pytest

from freefall.config import Config
from freefall.providers import FallbackProvider, get_planner_provider
from freefall.providers.base import Delta, Message, ProviderError


class _FailingProvider:
    name = "primary:test"

    def __init__(self, fail_after_yield: bool = False):
        self.fail_after_yield = fail_after_yield

    async def stream(self, messages, *, images=(), max_tokens=600):
        if self.fail_after_yield:
            yield Delta(text='say "partial"\n', offset=0)
            raise ProviderError("connection dropped mid-stream")
        raise ProviderError("rate limited (429)")
        yield  # pragma: no cover


class _OkProvider:
    name = "secondary:test"

    async def stream(self, messages, *, images=(), max_tokens=600):
        yield Delta(text='done "ok"\n', offset=0)


def test_fallback_provider_recovers_before_first_delta():
    async def run():
        fb = FallbackProvider(_FailingProvider(), _OkProvider())
        chunks = [str(d) async for d in fb.stream([Message(role="user", content="hi")])]
        assert chunks == ['done "ok"\n']

    asyncio.run(run())


def test_fallback_provider_does_not_switch_after_partial_output():
    async def run():
        fb = FallbackProvider(_FailingProvider(fail_after_yield=True), _OkProvider())
        with pytest.raises(ProviderError, match="mid-stream"):
            async for _ in fb.stream([Message(role="user", content="hi")]):
                pass

    asyncio.run(run())


def test_get_planner_provider_wraps_when_fallback_configured():
    cfg = Config(provider="fake:scripted", fallback_provider="fake:other")
    p = get_planner_provider(cfg.provider, cfg)
    assert isinstance(p, FallbackProvider)
    assert p.secondary.name.startswith("fake")

    plain = get_planner_provider("fake:scripted", Config(provider="fake:scripted"))
    assert not isinstance(plain, FallbackProvider)
