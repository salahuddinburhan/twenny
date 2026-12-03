# Twenty Questions: cost and speed report

Model: gpt-6-luna. Games played: 20 (20 won). Each game is a fixed script: 18 questions, 1 hint and a final correct guess (20 moves).

## Latency (seconds)

| What | Average | Median | 95th percentile | Slowest |
|---|---|---|---|---|
| Game (20 moves) | 21.64 | 21.20 | 24.24 | 24.31 |
| Model move | 1.14 | 1.07 | 1.65 | 3.05 |
| Model call | 1.14 | 1.07 | 1.65 | 3.04 |

## Tokens and calls (average per game)

- Model calls: 19.0
- Input tokens: 2943
- Output tokens: 774
- Retries after an unreadable reply (all games): 0

## Cost (USD)

Prices used: $0.1 per million input tokens, $0.5 per million output tokens.

| What | Average | Median | 95th percentile | Most expensive |
|---|---|---|---|---|
| One game | $0.00068 | $0.00068 | $0.00073 | $0.00076 |

Total for 20 games: $0.01363
