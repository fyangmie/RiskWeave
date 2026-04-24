# TASK_DYNAMIC_PLATFORM_MVP.md

## Project goal

Refactor the current fixed-5-stock risk prototype into a dynamic web MVP:

**A dynamic multi-asset risk-state identification and portfolio diagnosis platform**

The product should support:
- a larger configurable stock universe
- user-selectable portfolios of 1 to 5 stocks
- custom weights
- single-asset risk analysis mode
- portfolio diagnosis mode
- daily data refresh
- structured report output
- frontend pages driven by real analysis results

---

## Current baseline

The current system already has:
- risk-state model pipeline
- evaluation pipeline
- portfolio analysis pipeline
- demo JSON export
- frontend prototype pages

However, the current system is still limited by:
- fixed stock universe (originally 5 stocks)
- static demo-oriented data flow
- limited user interaction
- no real user stock selection workflow

---

## Product positioning

This is not an automated trading system.
This is not a profit-guarantee system.

This product is positioned as:

**A risk-state identification and portfolio diagnosis platform for small watchlists and small portfolios**

It is intended for:
- watchlist monitoring
- portfolio risk diagnosis
- research assistance
- daily risk reporting

Risk means:
> increased probability of future volatility expansion, deeper drawdown, or higher uncertainty over a short future horizon.

---

## Product requirements

### User interaction
Users should be able to:
1. choose 1 to 5 stocks from a configurable stock universe
2. assign custom weights or use equal weight
3. click one button to generate analysis
4. receive either:
   - single-asset analysis mode (if 1 stock)
   - portfolio diagnosis mode (if 2–5 stocks)

### Core pages
The product should include:
- /dashboard
- /analyze
- /asset/[symbol]
- /portfolio
- /report

### Data refresh
The system should support:
- daily end-of-day data refresh
- re-generation of latest risk analysis
- updated dashboard/report outputs

### Report generation
The system should generate:
- market overview summary
- asset detail summary
- portfolio diagnosis summary
- daily report payload

---

## Phase roadmap

### Phase A — Expand stock universe and retrain
Goal:
- expand from the current fixed 5-stock set to a larger configurable universe
- regenerate data
- retrain the risk model
- verify that the larger-universe pipeline still works

Deliverables:
- configurable ticker universe file
- updated preprocessing and data pipeline
- new trained checkpoint
- evaluation outputs for the expanded universe

### Phase B — Dynamic backend analysis for 1–5 stocks
Goal:
- support user-selected 1–5 stock portfolios
- support custom weights
- return single-asset analysis or portfolio analysis dynamically

Deliverables:
- dynamic analysis script / API-ready payload builder
- portfolio analysis JSON driven by selected symbols and weights

### Phase C — Dynamic frontend product flow
Goal:
- create stock selection page
- let users choose stocks and weights
- trigger analysis
- display dynamic asset/portfolio/report pages

Deliverables:
- /analyze page
- dynamic route behavior
- product-ready screenshots

### Phase D — Daily update mechanism
Goal:
- support end-of-day refresh
- regenerate latest outputs

Deliverables:
- update script
- updated latest JSON outputs
- documented update workflow

### Phase E — Model evidence enhancement
Goal:
- strengthen confidence in the model

Deliverables:
- risk-label sensitivity analysis
- threshold / calibration analysis
- per-stock balance analysis
- stronger explanation tags

### Phase F — Optional LLM report enhancement
Goal:
- generate better Chinese summary/report text based on real outputs

Deliverables:
- summary text generation
- report drafting helper
- explanation text generation

---

## Non-goals

Do not do these in the near-term MVP:
- real-time intraday market streaming
- automated trading
- complex multi-user permission system
- large-scale full-market production deployment
- complete architecture rewrite

---

## Engineering principles

1. Keep the current working pipeline as the stable baseline.
2. Use minimal necessary changes.
3. Do not overwrite the existing 5-stock competition-safe version.
4. Add new outputs in separate paths for the expanded-universe version.
5. Preserve compatibility where possible.
6. Prefer deterministic outputs over invented placeholders.

---

## Success criteria

The MVP is successful if:
- the stock universe is expanded
- the model is retrained successfully
- users can choose 1–5 stocks
- users can set weights
- the system can generate single-asset or portfolio analysis
- the frontend becomes dynamic
- daily refresh is supported
- the platform remains suitable for competition demo and business-style presentation