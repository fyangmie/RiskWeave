# STAGE_C_DYNAMIC_WEB_APP.md

## Stage C objective

Upgrade the current frontend prototype into a dynamic web MVP that allows users to:
- select 1 to 5 stocks from Universe v1
- optionally assign weights
- click one button to generate analysis
- receive either:
  - single-asset analysis mode
  - portfolio diagnosis mode

This stage should connect the frontend to the Phase B dynamic analysis layer.

---

## Product requirement

Users should be able to:

1. open an analysis page
2. choose 1 to 5 stocks from the configured stock universe
3. assign custom weights or choose equal weight
4. submit the analysis request
5. view results dynamically in the web app

System behavior:
- if 1 stock is selected:
  - show single-asset analysis mode
- if 2 to 5 stocks are selected:
  - show portfolio diagnosis mode

---

## Required implementation

### 1. New frontend page
Create a new page:
- /analyze

This page should contain:
- stock selector
- weight editor
- equal-weight shortcut
- reset action
- submit button
- result display area

### 2. Lightweight API layer
Create a lightweight API endpoint to trigger analysis from the frontend.

Preferred:
- local API route in the current frontend stack
or
- a minimal local service if needed

Suggested endpoint:
- POST /api/analyze

Input:
- symbols
- optional weights
- optional analysis_date

Output:
- dynamic JSON payload based on Phase B analysis logic

### 3. Reuse Phase B logic
Do not rewrite the analysis logic.
Reuse:
- run_selected_portfolio_analysis.py
or
- the same underlying analysis logic extracted in a reusable form

### 4. Result display
The frontend should render:

If 1 stock:
- asset summary
- current risk score
- risk level
- recent risk history
- explanation tags
- summary text

If 2–5 stocks:
- portfolio risk score
- portfolio risk level
- weighted average risk
- diversification / concentration
- risk contribution
- relation matrix
- suggested actions
- summary text

### 5. Validation UX
The page should clearly validate:
- minimum 1 stock
- maximum 5 stocks
- weight count matches symbol count
- weights sum correctly
- invalid ticker rejection
- error handling

---

## Constraints

1. Do not retrain model in this stage.
2. Do not redesign model.py.
3. Do not rebuild the whole frontend from scratch.
4. Do not add user login or multi-user support.
5. Do not invent fake data.
6. Keep the current dark financial dashboard style.
7. Keep Chinese product wording.

---

## Acceptance checklist

Stage C is accepted only if:

1. /analyze exists
2. user can select 1–5 stocks
3. user can input or auto-generate weights
4. clicking analyze returns real dynamic results
5. single-stock mode works
6. multi-stock mode works
7. frontend no longer depends only on static prebuilt JSON for this workflow
8. invalid input is handled clearly
9. results are screenshot-ready for competition use
