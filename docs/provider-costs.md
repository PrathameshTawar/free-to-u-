# Provider Cost Guide

Approximate cost of running Freefall for one active hour (~60–120 planner turns, 1 screenshot + prompt per turn). Actual billing depends on your provider's current token pricing, screen resolution (`max_edge`), and task length.

| Provider / Backend | Typical Cost / Hour | Notes |
| --- | --- | --- |
| `ollama:` / `lmstudio:` / `vllm:` | **$0.00** | Runs locally on your machine; no API key or network egress. |
| `chatgpt:` (Codex CLI) | **Included** | Uses your existing ChatGPT plan via `codex app-server`. |
| `gemini:gemini-3.5-flash-lite` | **~$0.05 – $0.15** | Low-cost vision + fast response. |
| `openai:gpt-6-luna` | **~$0.15 – $0.45** | Balanced speed and accuracy. |
| `openrouter:anthropic/claude-haiku-5.5` | **~$0.25 – $0.75** | Default overall pick in `model_picks.json`. |

## Controlling Spend

- Set `daily_budget_usd` in your `freefall.toml` (e.g. `daily_budget_usd = 2.0`) to cap daily estimated cloud spend.
- Lower `max_edge` (default `1280`) or `frames_per_turn` (`1`) to reduce vision token usage.
- Keep `stt = "whisper-local"` or an on-device speech model (`parakeet:v3`, `canary:180m-flash`) to avoid cloud STT charges.
