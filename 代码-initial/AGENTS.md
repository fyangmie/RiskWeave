# AGENTS.md

## Project purpose

This repository is being refactored from a paper-style stock return prediction project into a **risk-state identification and portfolio risk diagnosis system**.

The primary goal is **not** to maximize return prediction metrics or build an automated trading system.

The primary goal is to support a competition/project deliverable with:
- risk scoring
- multi-asset relation analysis
- portfolio diagnosis
- explainable outputs
- frontend/backend-ready JSON outputs

## Core product framing

Always treat this project as:

**A risk-state identification and portfolio diagnosis system for a small watchlist / small asset pool**

Do **not** frame it as:
- automated trading
- profit prediction
- alpha generation engine
- guaranteed return system
- buy/sell signal engine

Risk in this project means:

> Increased probability of future volatility expansion, deeper drawdown, or higher uncertainty over a short future horizon.

It does **not** mean guaranteed price decline.

## Scope boundary

This project is intentionally scoped to:
- a small joint asset pool (default: 5 stocks)
- watchlist / portfolio analysis scenarios
- competition-ready, explainable outputs
- stable end-to-end pipeline over theoretical scale

Do **not** optimize for:
- full-market large-scale graph computation
- ultra-high-frequency inference
- production trading deployment
- complex infrastructure beyond what is needed for the current repo

## Engineering principles

1. Prefer **minimal structural changes** over rewrites.
2. Preserve the existing working pipeline whenever possible.
3. Keep the current temporal + FFT + dynamic graph modeling structure unless a change is truly necessary.
4. Prioritize codebase consistency and reproducibility over experimental novelty.
5. Avoid introducing unrelated frameworks or large dependencies unless clearly justified.

## Task priority

When making changes, follow this priority order:

1. Keep the code runnable end-to-end
2. Align the task with **risk-state classification**
3. Make evaluation outputs support competition materials
4. Produce stable JSON/CSV outputs for future frontend/backend integration
5. Only then improve code cleanliness or aesthetics

## Modeling guidance

The current project should default to:
- risk-state classification
- BCE-first / stable training
- explainable evaluation
- portfolio-level postprocessing

Do not aggressively redesign the model in pursuit of paper metric reproduction.

Avoid large architecture rewrites unless explicitly required.

## Evaluation guidance

Evaluation should prioritize:
- AUC
- F1
- precision / recall
- risk stratification
- top-k risk hit analysis
- portfolio diagnosis support

Return-based backtest metrics may be kept only as secondary / appendix outputs.

## Output expectations

Code changes should support outputs usable by later platform work, including:
- CSV summaries
- evaluation figures
- JSON files for frontend mockup / backend API integration

Prefer stable, explicit field names.

## Documentation and naming

Use consistent language in code, comments, logs, and docs:
- risk
- risk state
- risk scoring
- portfolio diagnosis
- relation analysis
- watchlist analysis

Avoid using these as the main framing:
- return prediction
- profit prediction
- autonomous trading
- trading agent
- alpha engine

Legacy names may remain only where required for compatibility.

## Working style for this repository

When implementing a large task:
1. First inspect the relevant files
2. Propose a short file-by-file plan
3. Then implement changes
4. Summarize what changed and how to run it

When choices are ambiguous:
- prefer the option that preserves current pipeline stability
- prefer outputs that help competition deliverables
- avoid overengineering

## Expected deliverable quality

This repository is being prepared for a competition/project submission where:
- theory must be plausible
- outputs must look coherent and professional
- the pipeline must be explainable
- the system must appear productizable

Therefore, prioritize:
- consistency
- explainability
- structured outputs
- competition-readiness

over:
- chasing benchmark novelty
- speculative modeling complexity