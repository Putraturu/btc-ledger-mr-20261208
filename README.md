# BTC Ledger MR Bot

Mean-reversion trading bot (Python 3.13, stdlib only) for the make.fun
"BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty, $50 in USDC.

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Putraturu/btc-ledger-mr-20261208/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Putraturu/btc-ledger-mr-20261208/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Bounty page: https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4

## Run

```
python3.13 main.py
```

Reads one 15-minute candle JSON line per step on stdin (asset ETH/SOL/RAY quoted
in BTC), answers one decision line on stdout: buy 50% of holdings after a
>=180 bp down candle, sell 100% on a bounce or after 4 candles. Exact integer
math, fully deterministic. License: MIT.
