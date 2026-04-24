# STAGE_B_DYNAMIC_SELECTION_ANALYSIS.md

## Stage B objective

Implement dynamic analysis support for user-selected portfolios of 1 to 5 stocks based on the expanded Universe v1 outputs.

This stage should NOT redesign the model architecture.
This stage should NOT yet perform major frontend refactoring.
This stage should build the backend/script layer required for dynamic product behavior.

---

## Product requirement

Users should be able to:
- select 1 to 5 stocks from Universe v1
- optionally provide custom weights
- use equal weight if no weights are provided
- generate analysis dynamically

System behavior:
- if 1 stock is selected:
  - enter single-asset analysis mode
- if 2 to 5 stocks are selected:
  - enter portfolio diagnosis mode

---

## Inputs

Required:
- symbols: list of 1 to 5 tickers from Universe v1

Optional:
- weights: list of weights matching symbols
- analysis_date: target date; if omitted, use latest available Prediction_Date

Rules:
- min symbols = 1
- max symbols = 5
- if len(symbols) == 1:
  - weight defaults to 1.0
- if weights omitted for multiple symbols:
  - use equal weight
- if weights provided:
  - validate shape and sum

---

## Data source

Use the existing Universe v1 evaluation outputs rather than retraining again.

Primary source:
- 代码-initial/risk_universe_v1_outputs/evaluation_results/predictions_with_meta.csv

Optional supporting sources:
- per_stock_risk_metrics.csv
- risk_group_stats.csv
- topk_risk_hits.csv
- relation_matrix.csv (if needed)
- portfolio_analysis logic already implemented in build_portfolio_analysis.py

---

## Required implementation

### 1. Dynamic selection analysis script
Create a new script, suggested name:
- 代码-initial/run_selected_portfolio_analysis.py

This script should:
- accept symbols / weights / analysis_date
- validate inputs
- select the latest or requested data rows from predictions_with_meta.csv
- branch into:
  - single-asset analysis mode
  - portfolio diagnosis mode

### 2. Single-asset output
For 1 selected stock, output:
- selected_asset_analysis.json

Include:
- symbol
- analysis_date
- current_risk_score
- current_risk_level
- recent risk history
- future fields if available
- explanation tags
- short summary text

### 3. Portfolio output
For 2 to 5 selected stocks, output:
- selected_portfolio_analysis.json

Include:
- selected symbols
- weights
- portfolio_risk_score
- portfolio_risk_level
- weighted average risk
- diversification penalty
- concentration score
- risk_contribution_by_asset
- relation matrix
- suggested actions
- short summary text

### 4. Shared output payload
Also generate:
- request_payload.json
- selected_market_snapshot.json
- selected_report.json

Store outputs under:
- 代码-initial/risk_universe_v1_outputs/interactive_analysis/

---

## Implementation constraints

1. Do not redesign model.py in this stage.
2. Do not retrain in this stage unless absolutely blocked.
3. Do not touch frontend routes/pages in this stage.
4. Reuse existing risk outputs as much as possible.
5. Keep deterministic behavior only.
6. Do not invent fake data.
7. Handle null / NaN cleanly in JSON export.

---

## Acceptance checklist

Stage B is accepted only if:

1. User can specify 1 to 5 stocks.
2. User can specify or omit weights.
3. Single-stock mode works.
4. Multi-stock portfolio mode works.
5. Output JSON files are generated successfully.
6. Invalid inputs are rejected clearly.
7. Latest available date works by default.
8. Output structure is stable enough for frontend integration in Phase C.