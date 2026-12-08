#!/usr/bin/env python3
"""Mean-reversion trading bot for make.fun (15m candles, stdlib only).

Protocol (stdin/stdout, JSON lines):
  Input (one closed candle per line):
    {"asset":"ETH","t":<ms int>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
    Prices are decimal integer strings in pBTC per whole unit.

  Output (exactly one decision per input line, flushed):
    {"action":"hold"}
    {"action":"buy","pct":N}
    {"action":"sell","pct":N}   (N is a whole number 20..100)

Rules:
  - Any unreadable/invalid line => hold.
  - Read until EOF, then exit.
  - Never write anything else to stdout; diagnostics may go to stderr.
  - Deterministic: no randomness, no wall clock.

Strategy (per asset, mean reversion):
  - Track last decision time, whether a position is believed held, and a
    pending-order marker for each asset.
  - Order fill model: a buy/sell decided at candle time t fills at the next
    candle open, i.e. it is confirmed only when the next line for that asset
    arrives with t_next == t + 900000. If the next line is not exactly t+900000
    the pending order was rejected.
  - Decision (integer math only):
      move_bp = (close - open) * 10000 / open
    * If not held and move_bp <= -180: buy pct=50 (pending).
    * If held and (move_bp > 0 OR candles observed since buy fill >= 4):
        sell pct=100 (pending).
    * Else: hold.

Only ETH, SOL, RAY candles are expected (BTC is never sent), but unknown/extra
asset keys are handled gracefully.
"""

from __future__ import annotations

import json
import sys
from typing import Any

CANDLE_MS = 900_000
ENTRY_MOVE_BP = -180
MAX_HOLD_CANDLES = 4
BUY_PCT = 50
SELL_PCT = 100


def _is_int(value: Any) -> bool:
    """True for ints but not bools (bool is a subclass of int in Python)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_decimal_int_str(value: Any) -> int | None:
    """Parse a decimal integer string (e.g. "12345" or "-1") strictly.

    Returns the integer value, or None if invalid. Accepts only strings whose
    content is an optional leading '-' followed by digits (no spaces, no float
    notation, no empty string).
    """
    if not isinstance(value, str):
        return None
    if value == "":
        return None
    # Strict decimal integer form.
    if value[0] == "-":
        digits = value[1:]
    else:
        digits = value
    if digits == "" or not digits.isdigit():
        return None
    # Reject "-0" only? No need; not expected, but parsing is deterministic.
    try:
        n = int(value, 10)
    except ValueError:
        return None
    # Round-trip check guards against any surprising normalization.
    # For non-negative numbers canonical form has no leading zeros except "0".
    # We keep this lenient on leading zeros to avoid dropping valid data, but
    # require the string to be a plain decimal integer (already enforced).
    _ = n
    return n


def parse_candle(line: str) -> dict[str, Any] | None:
    """Parse and validate a candle line. Returns a normalized dict or None."""
    try:
        obj = json.loads(line)
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None

    asset = obj.get("asset")
    t = obj.get("t")
    if not isinstance(asset, str) or asset == "":
        return None
    if not _is_int(t):
        return None

    open_px = _parse_decimal_int_str(obj.get("open"))
    high_px = _parse_decimal_int_str(obj.get("high"))
    low_px = _parse_decimal_int_str(obj.get("low"))
    close_px = _parse_decimal_int_str(obj.get("close"))
    if open_px is None or high_px is None or low_px is None or close_px is None:
        return None

    # Prices must be non-negative.
    if open_px < 0 or high_px < 0 or low_px < 0 or close_px < 0:
        return None

    return {
        "asset": asset,
        "t": t,
        "open": open_px,
        "high": high_px,
        "low": low_px,
        "close": close_px,
    }


def compute_move_bp(open_px: int, close_px: int) -> int | None:
    """Compute (close-open)*10000/open using integer math.

    Returns None if the move cannot be computed (e.g. open is zero).
    Uses truncation-toward-zero integer division for determinism.
    """
    if open_px == 0:
        return None
    # Use integer arithmetic only. Python ints are big integers (exact).
    num = (close_px - open_px) * 10000
    if num >= 0:
        return num // open_px
    return -((-num) // open_px)


def make_decision(state: dict[str, Any], candle: dict[str, Any]) -> dict[str, Any]:
    """Apply fill resolution then decide for one candle. Mutates state."""
    t = candle["t"]
    open_px = candle["open"]
    close_px = candle["close"]

    # 1) Resolve pending order from the previous decision for this asset.
    pending = state["pending"]
    last_t = state["last_t"]
    if pending == "buy":
        if last_t is not None and t == last_t + CANDLE_MS:
            # Buy filled at this candle's open.
            state["held"] = True
            state["candles_since_fill"] = 0
        # If not exactly the next candle, the order was rejected.
        state["pending"] = None
    elif pending == "sell":
        if last_t is not None and t == last_t + CANDLE_MS:
            # Sell filled at this candle's open.
            state["held"] = False
            state["candles_since_fill"] = 0
        # If not exactly the next candle, the order was rejected.
        state["pending"] = None

    # 2) Compute move in basis points (integer math).
    move_bp = compute_move_bp(open_px, close_px)

    # 3) Decide.
    action: dict[str, Any] = {"action": "hold"}
    if not state["held"]:
        if move_bp is not None and move_bp <= ENTRY_MOVE_BP:
            action = {"action": "buy", "pct": BUY_PCT}
            state["pending"] = "buy"
    else:
        # This candle is observed while holding (including the fill candle).
        state["candles_since_fill"] += 1
        bounce = move_bp is not None and move_bp > 0
        timed_out = state["candles_since_fill"] >= MAX_HOLD_CANDLES
        if bounce or timed_out:
            action = {"action": "sell", "pct": SELL_PCT}
            state["pending"] = "sell"
        else:
            action = {"action": "hold"}

    # 4) Remember last decision.
    state["last_t"] = t
    state["last_action"] = action["action"]
    return action


def new_asset_state() -> dict[str, Any]:
    """Fresh per-asset state."""
    return {
        "last_t": None,          # time of last decision for this asset
        "last_action": None,     # "buy" | "sell" | "hold" | None
        "held": False,           # whether a position is believed held
        "pending": None,         # pending order: "buy" | "sell" | None
        "candles_since_fill": 0, # candles observed since last buy fill
    }


def emit(action: dict[str, Any]) -> None:
    """Write one decision line to stdout and flush."""
    sys.stdout.write(json.dumps(action, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main() -> None:
    states: dict[str, dict[str, Any]] = {}

    for raw_line in sys.stdin:
        # Normalize line ending; keep content otherwise.
        line = raw_line.rstrip("\n").rstrip("\r")
        candle = parse_candle(line)
        if candle is None:
            emit({"action": "hold"})
            continue

        asset = candle["asset"]
        state = states.get(asset)
        if state is None:
            state = new_asset_state()
            states[asset] = state

        try:
            action = make_decision(state, candle)
        except Exception:
            # Defensive: never crash on bad input/state; hold is always safe.
            action = {"action": "hold"}
            # Keep last_t/action consistent so future fill checks are sane.
            state["last_t"] = candle["t"]
            state["last_action"] = "hold"
            state["pending"] = None

        emit(action)


if __name__ == "__main__":
    main()
