"""Context compaction (#136) and daily budget cap (#152)."""

import pytest

from freefall.brain.prompt import build_context, compact_confirmed
from freefall.budget import BudgetExceeded, SpendTracker, estimate_turn_cost
from freefall.types import Frame


def test_compact_confirmed_summarizes_older_steps():
    assert compact_confirmed([]) == "none"
    short = ["click 1 2", 'type "hi"']
    assert compact_confirmed(short) == 'click 1 2; type "hi"'

    long_history = [f"click {i} {i}" for i in range(15)] + ['type "done"']
    compacted = compact_confirmed(long_history, keep=12)
    assert "[4 earlier steps compacted: 4x click]" in compacted
    assert "click 14 14" in compacted
    assert 'type "done"' in compacted

    ctx = build_context(
        task="Long task",
        frame=Frame(b"x", 100, 100, 1.0),
        turn=10,
        max_turns=20,
        held="none",
        confirmed=long_history,
        feedback=[],
    )
    assert "[4 earlier steps compacted: 4x click]" in ctx


def test_spend_tracker_records_and_enforces_daily_budget(tmp_path):
    tracker = SpendTracker(tmp_path, daily_budget_usd=0.01)
    assert tracker.spent_today() == 0.0
    tracker.check()

    assert estimate_turn_cost("ollama:qwen3-vl:8b", 4000, 400, 1) == 0.0
    assert estimate_turn_cost("chatgpt:", 4000, 400, 1) == 0.0
    paid = estimate_turn_cost("anthropic:claude-haiku-5.5", 4000, 400, 1)
    assert paid > 0.0

    tracker.record(0.005)
    assert tracker.spent_today() == pytest.approx(0.005)
    tracker.check()

    tracker.record(0.006)
    with pytest.raises(BudgetExceeded, match="daily budget cap reached"):
        tracker.check()
