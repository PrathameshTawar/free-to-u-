"""Daily spend meter and budget cap for cloud planner turns (#152)."""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

from .config import split_spec
from .providers.base import ProviderError

LOCAL_OR_INCLUDED_VENDORS = frozenset(
    {"fake", "ollama", "lmstudio", "vllm", "openai-compatible", "chatgpt", "codex"}
)

# Conservative approximate USD per 1M tokens (input, output) for spend estimation
# when a provider does not report exact billing in the stream.
_RATES_PER_M: dict[str, tuple[float, float]] = {
    "anthropic": (1.0, 5.0),
    "claude": (1.0, 5.0),
    "openai": (0.5, 2.0),
    "openai-responses": (0.5, 2.0),
    "gemini": (0.15, 0.6),
    "google": (0.15, 0.6),
    "openrouter": (0.8, 3.0),
    "deepseek": (0.27, 1.1),
    "vercel": (0.8, 3.0),
}


class BudgetExceeded(ProviderError):
    """Raised when `daily_budget_usd` has been reached for today."""


def estimate_turn_cost(provider_spec: str, input_chars: int = 0, output_chars: int = 0, images: int = 0) -> float:
    vendor, _ = split_spec(provider_spec)
    if vendor in LOCAL_OR_INCLUDED_VENDORS:
        return 0.0
    in_rate, out_rate = _RATES_PER_M.get(vendor, (1.0, 4.0))
    # Rough token estimate (~4 chars/token) + ~1000 tokens per screenshot frame
    in_tokens = max(0, input_chars) / 4.0 + max(0, images) * 1000.0
    out_tokens = max(0, output_chars) / 4.0
    return (in_tokens * in_rate + out_tokens * out_rate) / 1_000_000.0


class SpendTracker:
    """Tracks daily estimated USD spend in `<data_dir>/spend.json`."""

    def __init__(self, data_dir: str | Path, daily_budget_usd: float = 0.0):
        self.path = Path(data_dir) / "spend.json"
        self.daily_budget_usd = max(0.0, float(daily_budget_usd or 0.0))

    @staticmethod
    def _today() -> str:
        return dt.date.today().isoformat()

    def _read(self) -> dict[str, float]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(raw, dict):
            return {}
        return {str(k): float(v) for k, v in raw.items() if isinstance(v, (int, float))}

    def spent_today(self) -> float:
        return self._read().get(self._today(), 0.0)

    def check(self) -> None:
        if self.daily_budget_usd > 0 and self.spent_today() >= self.daily_budget_usd:
            raise BudgetExceeded(
                f"daily budget cap reached (${self.spent_today():.4f} / ${self.daily_budget_usd:.2f})"
            )

    def record(self, cost_usd: float) -> float:
        if cost_usd <= 0:
            return self.spent_today()
        data = self._read()
        today = self._today()
        data[today] = round(data.get(today, 0.0) + float(cost_usd), 6)
        # Keep only the last 30 days so the file stays tiny.
        for old in sorted(data)[:-30]:
            data.pop(old, None)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix="spend.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        return data[today]
