# API Contract

This project exports file-backed JSON artifacts for a risk-state identification and portfolio diagnosis workflow.
The API layer can serve these files directly.

## 1. GET /api/market-overview
Source file: `demo_json/market_overview.json`

Response fields:
- `as_of_date`: latest prediction date in `predictions_with_meta.csv`
- `task`: fixed string `risk_state_identification`
- `model_summary`: row from `evaluation_summary.csv`
- `risk_group_summary`: rows from `risk_group_stats.csv`
- `topk_risk_hits`: rows from `topk_risk_hits.csv`
- `tracked_assets`: list of symbols in the evaluation set

## 2. GET /api/asset/{symbol}
Source file: `demo_json/asset_detail_<SYMBOL>.json`

Response fields:
- `symbol`: stock symbol
- `latest_prediction`: latest row from `predictions_with_meta.csv` for the symbol
- `risk_level`: deterministic level derived from latest `Risk_Score`
- `per_stock_metrics`: row from `per_stock_risk_metrics.csv`
- `recent_history`: latest 10 rows from `predictions_with_meta.csv` for the symbol

## 3. POST /api/portfolio/analyze
Primary source file: `evaluation_results/portfolio_analysis.json`
Supplementary source file: `evaluation_results/portfolio_analysis.csv`

Request body:
- optional asset weights keyed by symbol
- if omitted, the backend may call `build_portfolio_analysis.py` with equal weights

Response fields:
- `analysis_date`
- `portfolio_risk_score`
- `portfolio_risk_level`
- `weighted_average_risk_score`
- `diversification_penalty`
- `concentration_score`
- `concentration_warning`
- `asset_count`
- `risk_contribution_by_asset`
- `suggested_actions`

## 4. GET /api/report/daily
Source file: `demo_json/daily_report.json`

Response fields:
- `report_date`
- `portfolio_summary`
- `market_snapshot`
- `top_risk_assets`

## File Production Flow
1. `preprocess_raw_data.py`
2. `training.py`
3. `evaluate.py`
4. `results.py`
5. `build_portfolio_analysis.py`
6. `export_demo_json.py`

## Required Evaluation Inputs
The portfolio and JSON export stage expects these files in `evaluation_results/`:
- `evaluation_summary.csv`
- `predictions_with_meta.csv`
- `risk_group_stats.csv`
- `topk_risk_hits.csv`
- `per_stock_risk_metrics.csv`

## Required predictions_with_meta.csv Fields
- `Prediction_Date`
- `Start_Date`
- `End_Date`
- `Stock`
- `Risk_Label`
- `Risk_Score`
- `Pred_Label`
- `Future_5D_Return`
- `Future_5D_Volatility`
- `Future_5D_MDD`
- optional compatibility fields: `Return_Label`, `Next_Return`
