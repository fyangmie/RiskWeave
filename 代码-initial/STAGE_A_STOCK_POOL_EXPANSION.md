# STAGE_A_STOCK_POOL_EXPANSION.md

## Stage A objective

Expand the current fixed 5-stock setup into a larger configurable stock universe and retrain the risk-state model on that universe.

This stage does NOT modify frontend interaction yet.
This stage does NOT implement user-selectable 1–5 stock analysis yet.
This stage focuses on the data/model foundation required for later dynamic selection.

---

## Universe v1

Use the following stock universe:

- AAPL
- MSFT
- GOOGL
- AMZN
- META
- NVDA
- TSLA
- AMD
- JPM
- XOM
- UNH
- COST

Historical start date:
- 2016-01-01

Frequency:
- daily

Default data source:
- Yahoo Finance / yfinance-compatible workflow

---

## Stage A deliverables

### 1. Configurable universe file
Create:
- configs/ticker_universe_v1.json

### 2. Market data download/update support
Implement or refactor scripts so that the larger ticker universe can be downloaded/refreshed cleanly.

Expected behavior:
- fetch data for all configured tickers
- store raw data in a structured folder
- do not overwrite the legacy 5-stock baseline unless explicitly requested

### 3. Preprocessing support for configurable stock universe
Refactor preprocessing so it supports:
- stocks-config input
- configurable start date
- expanded stock universe
- regenerated processed sequence dataset
- regenerated primitive daily dataset

### 4. Retraining on the expanded universe
Retrain the risk-state model using:
- Risk_Label
- current stable risk-state logic
- minimal necessary code changes
- current model architecture preserved unless blocked by shape issues

### 5. Evaluation on the expanded universe
Generate:
- evaluation_summary.csv
- predictions_with_meta.csv
- risk_group_stats.csv
- topk_risk_hits.csv
- per_stock_risk_metrics.csv
- standard figures

---

## Implementation constraints

1. Keep the existing stable competition version intact.
2. Create separate outputs for the expanded-universe experiment.
3. Do not touch frontend in this stage.
4. Do not yet implement variable-size 1–5 stock inference logic in this stage.
5. Do not aggressively rewrite the model.
6. If shape issues occur because num_stocks changes from 5 to 12, patch the minimum necessary code only.

---

## Expected output paths

Suggested outputs:

- configs/ticker_universe_v1.json
- raw_data/universe_v1/
- code-initial/processed_stock_sequences_universe_v1.csv
- code-initial/primitive_daily_data_universe_v1.csv
- code-initial/risk_universe_v1_outputs/

Within:
- checkpoints/
- logs/
- evaluation_results/

---

## Acceptance checklist

Stage A is accepted only if:

1. The larger stock universe config exists.
2. Raw data for all configured tickers can be downloaded or loaded.
3. Processed sequence data is regenerated for the expanded universe.
4. Training completes and produces a new checkpoint.
5. Evaluation completes and produces the required CSV/PNG outputs.
6. predictions_with_meta.csv contains entries for all configured tickers.
7. per_stock_risk_metrics.csv covers all configured tickers.
8. risk_group_stats.csv shows meaningful group separation.
9. The legacy 5-stock baseline remains runnable.

---

## Quality targets (not absolute pass/fail)

Preferred targets:
- AUC around or above 0.60
- high-risk group future volatility > low-risk group future volatility
- high-risk group absolute drawdown > low-risk group absolute drawdown
- no catastrophic collapse in per-stock metrics

If targets are missed:
- report clearly
- do not hide failures
- summarize likely causes