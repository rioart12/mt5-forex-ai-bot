# MT5 Forex AI Trading & Backtesting Pipeline

Algorithmic trading research and execution pipeline for **EURUSD (H1 timeframe)** combining technical indicator engineering, a candle-by-candle backtesting engine with drawdown-aware risk management, and a MetaTrader 5 live execution module.

## Architecture

- **Feature Engineering (`src/features/feature_engineering.py`):** Computes moving averages (`MA_10`, `MA_50`, `MA_200`), volatility (`ATR_14`, `ATR_Mean_50`), momentum (`RSI_14`, `MACD`, `MACD_Signal`, `MACD_Hist`), trend strength (`ADX_14`), and returns.
- **Model Training & Labeling (`src/models/`):** Prepares labeled historical setups and trains a Random Forest signal classifier (`rf_model.pkl`).
- **Backtesting Engine (`src/backtesting/engine.py`):** Simulates execution with spread (`1.5` pips default), slippage (`0.5` pips default), dynamic drawdown risk throttling (halving risk above 10% drawdown and halting above 20%), and trailing stop tracking.
- **Risk Management (`src/risk_management/risk_manager.py`):** Computes position lot sizing from account balance, risk percentage, and stop-loss distance (`pip_value = $10` standard lot reference), plus Stop Loss / Take Profit targets.
- **Live MT5 Execution (`main.py`, `src/execution/mt5_executor.py`):** Connects to MetaTrader 5, guards against duplicate open positions, computes features on the latest 300 H1 candles, and logs execution decisions (`src/monitoring/audit_logger.py`).

## Repository Structure

```text
.
├── main.py                           # Live MT5 inference & execution loop
├── requirements.txt                  # Python dependencies
├── notebooks/                        # Exploratory modeling notebooks
└── src/
    ├── backtesting/engine.py         # Candle-by-candle simulation & equity tracking
    ├── data_collection/data_loader.py
    ├── execution/mt5_executor.py     # MetaTrader 5 bridge
    ├── features/feature_engineering.py
    ├── models/                       # Labeling & Random Forest trainer
    ├── monitoring/audit_logger.py    # Execution & error logging
    └── risk_management/risk_manager.py
```

## Setup

```bash
pip install -r requirements.txt
python src/risk_management/risk_manager.py
```

*Disclaimer: Historical OHLCV datasets (`dataset forex/`), processed feature CSVs, trained `.pkl` binaries, and trading logs are excluded from git tracking. Use for educational and backtesting research only.*
