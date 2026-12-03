# Cost and latency estimate

**Run:** 3 December 2026, 20 full games with `report.py --runs 20`, model **gpt-6-luna**.
**Prices used:** $0.10 per million input tokens, $0.50 per million output tokens (from `.env`).
Each game follows the fixed script: 18 questions, 1 hint and 1 correct guess = 20 moves and 19 paid model calls.
All 20 games were won, and no reply had to be retried. Full tables: [cost_report.md](cost_report.md), [cost_report.csv](cost_report.csv).

## Latency

| | Average | 95th percentile |
|---|---|---|
| AI response per question (one model move) | **1.14 s** | **1.65 s** |
| Whole 20-move game, model time only | 21.6 s | 24.2 s |

For the player, an answer arrives about one second after pressing **Ask**. That's quick enough to feel like a
conversation. Elder Hoot's "thinking" pose and the thinking sound cover the wait, and the slowest call in the run
(3.0 s) is still under the point where it feels broken. Typing and thinking take far longer than the model does,
so a real game lasts minutes, not 22 seconds.

## Cost

| | Cost (USD) |
|---|---|
| Average game | **$0.00068** (median $0.00068, 95th percentile $0.00073) |
| 100 games (average × 100) | **$0.068** |
| 1,000 games (average × 1,000) | **$0.68** |

An average game uses about 2,940 input tokens and 774 output tokens. Input is 80% of the tokens but only about 43% of
the cost, because output tokens are five times dearer. Since players bring their own key, a player would need about 1,500
games to spend one dollar.

## One idea to lower cost and latency

**Shorter replies.** About 57% of the cost is output tokens: roughly 40 output tokens per call to say one word
(*yes*, *no*, *sometimes* or *unsure*), because of the JSON wrapper and any extra or reasoning tokens the model produces. Asking for a single-word
reply with a small `max_tokens` limit (or OpenAI's structured output with an enum) should bring output to about 5–10 tokens
per call. I expect cost per game to fall by about half (to roughly $0.0003–0.0004) and each answer to arrive
0.2–0.4 s sooner, since generation time grows with output length. The second step would be to put the fixed part of the host
prompt (rules and facts) first, so OpenAI's automatic prompt caching can discount the repeated input tokens.
