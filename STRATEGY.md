# Strategy: Per-Asset Mean Reversion (15m candles)

## Overview

This bot trades ETH, SOL, and RAY perpetual-style candle signals on make.fun using a simple mean-reversion rule. It is deterministic, stdlib-only, and processes one closed 15-minute candle per line.

## Signal

For each candle, compute the intra-candle move in basis points using **exact integer math**:

```
move_bp = (close - open) * 10000 / open
```

All prices are decimal integer strings in pBTC per whole unit, so the computation uses Python big integers (no floats, no rounding surprises).

## Decision rules (per asset)

State tracked per asset:
- `held` — whether a position is believed to be open.
- `pending` — whether the last decision was a buy/sell waiting to fill.
- `last_t` — timestamp of the last decision.
- `candles_since_fill` — number of candles observed since the last buy filled.

**Fill model (conservative):** an order decided at candle time `t` fills at the next candle open. On the next line for the same asset:
- if the timestamp is exactly `t + 900000` and the previous decision was `buy`, the position is marked held;
- if it is exactly `t + 900000` and the previous decision was `sell`, the position is marked flat;
- if the next line is not exactly `t + 900000`, the pending order is treated as rejected (no state change to held/flat).

**Entry:** when not held and `move_bp <= -180` (a -1.80% or worse candle), emit:

```json
{"action":"buy","pct":50}
```

The 50% size limits exposure per signal and leaves room for risk management across assets.

**Exit:** when held and (`move_bp > 0` OR `candles_since_fill >= 4`), emit:

```json
{"action":"sell","pct":100}
```

This exits on a bounce (green candle) or after 4 observed candles as a time stop.

**Otherwise:** emit `{"action":"hold"}`.

## Parameters

| Parameter | Value | Rationale |
|---|---:|---|
| Entry threshold | `-180` bp | Requires a meaningful dip, filtering noise while catching oversold 15m candles. |
| Buy size | `50%` | Conservative sizing; avoids over-committing on a single signal. |
| Sell size | `100%` | Fully exits the position to reset state cleanly. |
| Time stop | `4` candles | 1 hour max hold limits drawdown when mean reversion fails. |
| Bounce exit | `move_bp > 0` | Takes the first rebound, capturing the reversion edge. |

## Fee / drawdown reasoning

- **Fees:** round-trip fees eat small edges. The -180 bp entry threshold is chosen so the expected rebound has room above typical taker fees; the 50% entry and full exit keep turnover controlled.
- **Drawdown control:** the 4-candle (1 hour) time stop caps exposure during trend moves against the position. Selling on any bounce prefers quick, small wins over holding through deeper drawdowns.
- **No pyramiding:** the bot only buys when flat, preventing runaway position growth.
- **Gap safety:** if a candle is missing (not exactly `t+900000`), pending orders are assumed rejected rather than phantom-filled, avoiding stale position assumptions.

## Robustness

- Invalid JSON, wrong types, missing fields, or bad price strings produce `{"action":"hold"}`.
- Integer-only arithmetic; no floats, no randomness, no wall-clock.
- Per-asset independent state; BTC lines are never sent but unknown assets are handled gracefully.
- Output is one JSON object per input line, flushed immediately; nothing else on stdout.
