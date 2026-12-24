"""Provider registry: "vendor:model" -> Provider instance (lazy imports)."""

from __future__ import annotations

import importlib
import inspect
from collections.abc import AsyncIterator, Callable, Sequence
from typing import Any

from ..config import Config, ConfigError, split_spec
from .base import Frame, Message, Provider, ProviderError, StreamTiming, ToolSpec

__all__ = [
    "FallbackProvider",
    "get_planner_provider",
    "get_provider",
    "VENDORS",
    "Provider",
    "Message",
    "Frame",
    "ToolSpec",
    "StreamTiming",
    "ProviderError",
]

# vendor alias -> module name inside freefall.providers
VENDORS: dict[str, str] = {
    "openai": "openai_responses",
    "openai-responses": "openai_responses",
    "openai-realtime": "openai_realtime",
    "realtime": "openai_realtime",
    "anthropic": "anthropic",
    "claude": "anthropic",
    "gemini": "gemini",
    "google": "gemini",
    "gemini-live": "gemini_live",
    "gemini-computer-use": "gemini_computer_use",
    "openrouter": "openrouter",
    "deepseek": "deepseek",
    "vercel": "vercel",
    "openai-compatible": "openai_compatible",
    "ollama": "openai_compatible",
    "lmstudio": "openai_compatible",
    "vllm": "openai_compatible",
    "chatgpt": "chatgpt",
    "codex": "chatgpt",
    "fake": "fake",
}


def instantiate(module: Any, suffix: str, rest: str, config: Config, **extra: Any) -> Any:
    """Call module.create(rest, config) or fall back to a `*<suffix>` class."""
    create = getattr(module, "create", None)
    if callable(create):
        return create(rest, config, **extra) if extra else create(rest, config)
    for _, cls in inspect.getmembers(module, inspect.isclass):
        if cls.__module__ == module.__name__ and cls.__name__.endswith(suffix):
            params = inspect.signature(cls).parameters
            kwargs: dict[str, Any] = {}
            if "model" in params:
                kwargs["model"] = rest
            if "config" in params:
                kwargs["config"] = config
            kwargs.update({k: v for k, v in extra.items() if k in params})
            return cls(**kwargs)
    raise ValueError(f"{module.__name__} has no create() or *{suffix} class")


def get_provider(spec: str, config: Config | None = None) -> Provider:
    config = config or Config()
    vendor, model = split_spec(spec)
    mod_name = VENDORS.get(vendor)
    if mod_name is None:
        raise ConfigError(f"unknown provider vendor {vendor!r}; known: {', '.join(sorted(VENDORS))}")
    if not model and vendor not in ("fake", "chatgpt", "codex"):  # chatgpt: = Codex's default model
        raise ConfigError(f"provider spec {spec!r} needs a model, e.g. {vendor}:<model>")
    try:
        module = importlib.import_module(f"{__name__}.{mod_name}")
    except ModuleNotFoundError as exc:
        raise ConfigError(f"provider {vendor!r} is not available in this build ({exc.name})") from exc
    extra = {"vendor": vendor} if mod_name == "openai_compatible" else {}
    return instantiate(module, "Provider", model, config, **extra)


class FallbackProvider:
    """Wrap a primary provider with a secondary provider used if the primary
    raises `ProviderError` before yielding any output (#137)."""

    def __init__(self, primary: Provider, secondary: Provider):
        self.primary = primary
        self.secondary = secondary
        self.name = getattr(primary, "name", str(primary))
        self.supports_images: bool = getattr(primary, "supports_images", True)
        self.supports_audio_in: bool = getattr(primary, "supports_audio_in", False)

    def __getattr__(self, item: str) -> Any:
        return getattr(self.primary, item)

    async def warm(self) -> None:
        warm = getattr(self.primary, "warm", None)
        if callable(warm):
            await warm()

    async def stream(
        self,
        messages: list[Message],
        *,
        images: Sequence[Frame] = (),
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 800,
    ) -> AsyncIterator[str]:
        kwargs: dict[str, Any] = {"images": images, "max_tokens": max_tokens}
        if tools:
            kwargs["tools"] = tools
        yielded = False
        try:
            async for delta in self.primary.stream(messages, **kwargs):
                yielded = True
                yield delta
            return
        except ProviderError:
            if yielded:
                raise
        async for delta in self.secondary.stream(messages, **kwargs):
            yield delta


def get_planner_provider(
    spec: str,
    config: Config | None = None,
    factory: Callable[[str, Config | None], Provider] = get_provider,
) -> Provider:
    """Return `factory(spec, config)`, wrapped with `config.fallback_provider`
    when configured and different from `spec`."""
    config = config or Config()
    primary = factory(spec, config)
    fb = getattr(config, "fallback_provider", "").strip()
    if fb and fb != spec:
        return FallbackProvider(primary, factory(fb, config))
    return primary
