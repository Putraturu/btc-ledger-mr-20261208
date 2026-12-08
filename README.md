# Mean-Reversion Bot (make.fun)

A small, deterministic Python trading bot entry for a make.fun 15-minute candle competition.

## What it is

- Single-file bot: `main.py`
- Python 3.13 stdlib only (also runs on Python 3.12+)
- Per-asset mean-reversion strategy for ETH/SOL/RAY candle streams
- Exact integer math for signal calculations

## How to run

```bash
python3.13 main.py
# or
python3 main.py
```

The bot reads JSON lines from stdin and writes one JSON decision line to stdout per input line.

## Protocol

Input (one closed 15-minute candle per line):

```json
{"asset":"ETH","t":1700000000000,"open":"100","high":"110","low":"90","close":"95","volume":"0"}
```

- `asset`: asset symbol (e.g. `ETH`, `SOL`, `RAY`)
- `t`: candle timestamp in milliseconds (integer)
- `open/high/low/close`: decimal integer strings in pBTC per whole unit

Output (one per input line, flushed):

```json
{"action":"hold"}
{"action":"buy","pct":50}
{"action":"sell","pct":100}
```

- `pct` is a whole number from 20 to 100.
- Any unreadable/invalid input line produces `{"action":"hold"}`.
- No other stdout output; diagnostics (if any) go to stderr.

## Strategy

See [STRATEGY.md](STRATEGY.md).

## License

MIT (see [LICENSE](LICENSE)).
