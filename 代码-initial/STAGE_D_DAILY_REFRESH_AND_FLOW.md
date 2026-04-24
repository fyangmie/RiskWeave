# STAGE_D_DAILY_REFRESH_AND_FLOW.md

## Stage D objective

Upgrade the current dynamic web MVP so that it supports:
1. daily end-of-day data refresh
2. regeneration of latest risk analysis outputs
3. better flow between analyze results and the main product pages

This stage should make the platform feel more like a real daily-use product.

---

## Main goals

### Goal 1 — Daily refresh workflow
The system should support a repeatable daily update workflow:
- update Universe v1 raw data
- refresh processed datasets if needed
- regenerate latest analysis outputs
- refresh dashboard/report-facing data

### Goal 2 — Result flow consistency
The platform should better align around the most recent dynamic analysis outputs.
After the user runs a new analysis, the relevant pages should feel consistent with that latest result.

### Goal 3 — Product polish
Add more product-ready wording and better handling of incomplete future windows.

---

## Required implementation

### 1. Daily update script
Create a new script, suggested name:
- 代码-initial/update_daily_data.py

This script should:
- read Universe v1 config
- update raw daily data to the latest available trading day
- avoid full unnecessary redownload if possible
- reuse existing local CSV files when available
- regenerate latest data artifacts needed by the platform

At minimum, the script should support:
- refresh raw data
- rerun preprocessing
- optionally rerun evaluation / latest output generation if needed
- refresh latest demo / interactive payloads

### 2. Stable latest output location
Define a stable location for latest platform-facing outputs, for example:
- 代码-initial/risk_universe_v1_outputs/latest_runtime/

This directory should contain the latest platform-usable result set, such as:
- latest_market_overview.json
- latest_asset_analysis.json
- latest_portfolio_analysis.json
- latest_report.json
- latest_snapshot.json

or another clearly documented equivalent structure.

### 3. Dynamic result flow alignment
Ensure that the frontend main pages can use the latest dynamic analysis outputs more consistently.

Preferred direction:
- after /analyze completes, its latest result should be saved in a stable location
- dashboard / portfolio / report can reuse that latest result or summary payload when appropriate

Do not rebuild the app architecture from scratch.

### 4. Better null / incomplete-window wording
When future fields are not available due to horizon not being closed, do not show raw null/NaN.
Use clearer wording such as:
- 未来窗口未闭合
- 暂无可验证结果

### 5. Product summary text
Improve the generated summary wording for:
- dashboard summary
- asset summary
- portfolio summary
- report summary

The output should feel like a real risk platform rather than a raw analysis dump.

---

## Constraints

1. Do not redesign model.py.
2. Do not retrain the model architecture in this stage.
3. Keep the current local single-user MVP structure.
4. Do not add login/user auth.
5. Do not add real-time streaming.
6. Prefer minimal changes and reuse current analysis pipeline.
7. Keep all outputs deterministic and based on real results.

---

## Suggested outputs

### Scripts
- 代码-initial/update_daily_data.py

### Latest runtime output directory
Suggested:
- 代码-initial/risk_universe_v1_outputs/latest_runtime/

### Updated frontend integration
Main pages should better reflect the latest analysis run:
- /dashboard
- /portfolio
- /report

---

## Acceptance checklist

Stage D is accepted only if:

1. a daily refresh script exists
2. the refresh script runs without breaking the current Universe v1 pipeline
3. latest runtime outputs are generated in a stable path
4. dashboard / portfolio / report can use or reflect the latest analysis outputs more naturally
5. null / incomplete future window fields are handled with user-friendly wording
6. product summary text is improved
7. the app remains screenshot-ready for competition demo