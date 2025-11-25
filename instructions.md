# 🚨 Fix Backtest Engine to Match ATR Python Script Exactly

The ATR strategy logic is correct, but the backtest ENGINE still does NOT match the standalone reference backtest.

Standalone Python results:
- Trades: 9
- Much lower fees
- Smooth equity curve

App results:
- Trades: 77
- Extremely high fees ($1540)
- Different return

This means the backtest engine is not executing positions correctly.

## Fix Required
The engine must follow the Python script execution model:

### 1️⃣ Position Persistence
Do NOT close a position when signal = 0.

Position rules:
- signal = 1  → go long
- signal = -1 → go short
- signal = 0  → HOLD the previous position (do NOT close)

Equivalent to:

position = signal.ffill().fillna(0)


### 2️⃣ Trade Detection
Trade count increments ONLY when position CHANGES:

if position[i] != position[i-1]:
trade_count += 1


### 3️⃣ Fees
Apply fees ONLY when position changes.
Remove per-candle fees.

Fees should be:

if position changes:
fee = abs(position change) * fee_percent


### 4️⃣ Entry/Exit
There must NOT be an automatic close when signal = 0.
The position should stay until new signal.

### 5️⃣ Update Backtest Engine
Modify backend/backtesting/backtest_engine.py (or equivalent) to:

- use `position = indicators_df['position']` directly
- compute strategy returns EXACTLY as Python script:
strategy_ret = position.shift(1) * returns

- compute equity = (1 + strategy_ret).cumprod()

### 6️⃣ After implementing, STOP and ask:
“ATR backtest engine updated. Do you want me to run a test comparison?”

Do NOT continue automatically.
