import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Build deterministic portfolio-level risk analysis from evaluation outputs.")
    parser.add_argument("--result-dir", type=Path, default=script_dir / "test_outputs" / "evaluation_results")
    parser.add_argument("--predictions-path", type=Path, default=None)
    parser.add_argument("--weights-json", type=Path, default=None)
    parser.add_argument("--output-json", type=Path, default=None)
    parser.add_argument("--output-csv", type=Path, default=None)
    parser.add_argument("--relation-csv", type=Path, default=None)
    return parser.parse_args()


def load_weights(weights_path: Path | None, stocks):
    if weights_path is None:
        value = 1.0 / len(stocks)
        return {stock: value for stock in stocks}
    data = json.loads(weights_path.read_text())
    weights = {stock: float(data.get(stock, 0.0)) for stock in stocks}
    total = sum(weights.values())
    if total <= 0:
        value = 1.0 / len(stocks)
        return {stock: value for stock in stocks}
    return {stock: value / total for stock, value in weights.items()}


def classify_level(score: float):
    if score >= 0.67:
        return "High"
    if score >= 0.40:
        return "Medium"
    return "Low"


def build_relation_matrix(predictions: pd.DataFrame):
    frame = predictions.copy()
    frame["Prediction_Date"] = pd.to_datetime(frame["Prediction_Date"])
    pivot = frame.pivot_table(index="Prediction_Date", columns="Stock", values="Risk_Score", aggfunc="mean").sort_index()
    if pivot.shape[0] < 2:
        corr = pd.DataFrame(np.eye(len(pivot.columns)), index=pivot.columns, columns=pivot.columns)
    else:
        corr = pivot.corr().fillna(0.0)
        corr_values = corr.to_numpy(copy=True)
        np.fill_diagonal(corr_values, 1.0)
        corr = pd.DataFrame(corr_values, index=corr.index, columns=corr.columns)
    return corr


def build_asset_snapshot(predictions: pd.DataFrame):
    frame = predictions.copy()
    frame["Prediction_Date"] = pd.to_datetime(frame["Prediction_Date"])
    latest_date = frame["Prediction_Date"].max()
    latest = frame[frame["Prediction_Date"] == latest_date].copy()
    latest = latest.sort_values("Stock").reset_index(drop=True)
    latest["Prediction_Date"] = latest["Prediction_Date"].dt.strftime("%Y-%m-%d")
    return latest, latest_date.strftime("%Y-%m-%d")


def build_analysis(predictions: pd.DataFrame, weights: dict):
    relation = build_relation_matrix(predictions)
    latest, latest_date = build_asset_snapshot(predictions)

    avg_abs_corr = {}
    for stock in latest["Stock"]:
        peers = relation.loc[stock].drop(index=stock, errors="ignore") if stock in relation.index else pd.Series(dtype=float)
        avg_abs_corr[stock] = float(peers.abs().mean()) if not peers.empty else 0.0

    contributions = []
    raw_contrib = []
    for row in latest.itertuples(index=False):
        weight = float(weights.get(row.Stock, 0.0))
        corr_mult = 1.0 + avg_abs_corr.get(row.Stock, 0.0)
        contrib = weight * float(row.Risk_Score) * corr_mult
        raw_contrib.append(contrib)
        contributions.append(
            {
                "stock": row.Stock,
                "weight": weight,
                "risk_score": float(row.Risk_Score),
                "pred_label": int(row.Pred_Label),
                "future_5d_volatility": float(row.Future_5D_Volatility),
                "future_5d_mdd": float(row.Future_5D_MDD),
                "avg_abs_corr": avg_abs_corr.get(row.Stock, 0.0),
                "raw_contribution": contrib,
            }
        )

    raw_total = float(sum(raw_contrib))
    for item in contributions:
        item["risk_contribution"] = float(item["raw_contribution"] / raw_total) if raw_total > 0 else 0.0
        del item["raw_contribution"]

    weighted_score = float(sum(float(weights.get(row.Stock, 0.0)) * float(row.Risk_Score) for row in latest.itertuples(index=False)))
    diversification_penalty = float(sum(float(weights.get(stock, 0.0)) * avg_abs_corr.get(stock, 0.0) for stock in weights))
    portfolio_risk_score = min(1.0, weighted_score * (1.0 + 0.35 * diversification_penalty))

    concentration_score = float(sum(weight ** 2 for weight in weights.values()))
    concentration_warning = concentration_score >= 0.30
    portfolio_risk_level = classify_level(portfolio_risk_score)

    suggested_actions = []
    if portfolio_risk_level == "High":
        suggested_actions.append("Reduce exposure to the highest-contribution assets.")
        suggested_actions.append("Rebalance toward lower-risk names or hold more cash.")
    elif portfolio_risk_level == "Medium":
        suggested_actions.append("Monitor high-risk names and tighten portfolio review frequency.")
        suggested_actions.append("Consider trimming concentrated positions.")
    else:
        suggested_actions.append("Portfolio risk is currently contained; keep monitoring regime changes.")
    if concentration_warning:
        suggested_actions.append("Portfolio concentration is elevated; diversify weights across assets.")

    analysis = {
        "analysis_date": latest_date,
        "portfolio_risk_score": portfolio_risk_score,
        "portfolio_risk_level": portfolio_risk_level,
        "weighted_average_risk_score": weighted_score,
        "diversification_penalty": diversification_penalty,
        "concentration_score": concentration_score,
        "concentration_warning": concentration_warning,
        "asset_count": int(len(latest)),
        "risk_contribution_by_asset": contributions,
        "suggested_actions": suggested_actions,
    }
    return analysis, relation


def main():
    args = parse_args()
    predictions_path = args.predictions_path or (args.result_dir / "predictions_with_meta.csv")
    if not predictions_path.exists():
        raise FileNotFoundError(f"Predictions file not found: {predictions_path}")

    predictions = pd.read_csv(predictions_path)
    required = {"Prediction_Date", "Stock", "Risk_Score", "Pred_Label", "Future_5D_Volatility", "Future_5D_MDD"}
    missing = required - set(predictions.columns)
    if missing:
        raise ValueError(f"Predictions file missing required columns: {sorted(missing)}")

    stocks = sorted(predictions["Stock"].unique().tolist())
    weights = load_weights(args.weights_json, stocks)
    analysis, relation = build_analysis(predictions, weights)

    output_json = args.output_json or (args.result_dir / "portfolio_analysis.json")
    output_csv = args.output_csv or (args.result_dir / "portfolio_analysis.csv")
    relation_csv = args.relation_csv or (args.result_dir / "relation_matrix.csv")

    output_json.write_text(json.dumps(analysis, indent=2, ensure_ascii=False))
    pd.DataFrame(analysis["risk_contribution_by_asset"]).to_csv(output_csv, index=False)
    relation.to_csv(relation_csv)

    print(json.dumps(analysis, indent=2, ensure_ascii=False))
    print(f"Saved portfolio analysis to {output_json}")


if __name__ == "__main__":
    main()
