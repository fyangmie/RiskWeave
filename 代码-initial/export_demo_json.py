import argparse
import json
from pathlib import Path

import pandas as pd


def parse_args():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Export deterministic demo JSON outputs from risk evaluation artifacts.")
    parser.add_argument("--result-dir", type=Path, default=script_dir / "test_outputs" / "evaluation_results")
    parser.add_argument("--output-dir", type=Path, default=script_dir / "test_outputs" / "demo_json")
    parser.add_argument("--portfolio-json", type=Path, default=None)
    return parser.parse_args()


def load_required_csv(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    return pd.read_csv(path)


def latest_asset_rows(predictions: pd.DataFrame):
    frame = predictions.copy()
    frame["Prediction_Date"] = pd.to_datetime(frame["Prediction_Date"])
    latest_date = frame["Prediction_Date"].max()
    latest = frame[frame["Prediction_Date"] == latest_date].copy().sort_values("Stock")
    latest["Prediction_Date"] = latest["Prediction_Date"].dt.strftime("%Y-%m-%d")
    return latest, latest_date.strftime("%Y-%m-%d")


def stock_level_from_score(score: float):
    if score >= 0.67:
        return "High"
    if score >= 0.40:
        return "Medium"
    return "Low"


def main():
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    summary = load_required_csv(args.result_dir / "evaluation_summary.csv")
    predictions = load_required_csv(args.result_dir / "predictions_with_meta.csv")
    risk_group_stats = load_required_csv(args.result_dir / "risk_group_stats.csv")
    topk = load_required_csv(args.result_dir / "topk_risk_hits.csv")
    per_stock = load_required_csv(args.result_dir / "per_stock_risk_metrics.csv")

    portfolio_path = args.portfolio_json or (args.result_dir / "portfolio_analysis.json")
    if not portfolio_path.exists():
        raise FileNotFoundError(f"Portfolio analysis json not found: {portfolio_path}")
    portfolio = json.loads(portfolio_path.read_text())

    latest, latest_date = latest_asset_rows(predictions)

    market_overview = {
        "as_of_date": latest_date,
        "task": "risk_state_identification",
        "model_summary": summary.iloc[0].to_dict(),
        "risk_group_summary": risk_group_stats.to_dict(orient="records"),
        "topk_risk_hits": topk.to_dict(orient="records"),
        "tracked_assets": sorted(predictions["Stock"].unique().tolist()),
    }
    (args.output_dir / "market_overview.json").write_text(json.dumps(market_overview, indent=2, ensure_ascii=False))

    for stock in sorted(predictions["Stock"].unique().tolist()):
        stock_pred = predictions[predictions["Stock"] == stock].copy()
        stock_pred = stock_pred.sort_values("Prediction_Date")
        latest_row = stock_pred.iloc[-1].to_dict()
        stock_metrics = per_stock[per_stock["Stock"] == stock]
        stock_payload = {
            "symbol": stock,
            "latest_prediction": latest_row,
            "risk_level": stock_level_from_score(float(latest_row["Risk_Score"])),
            "per_stock_metrics": stock_metrics.iloc[0].to_dict() if not stock_metrics.empty else {},
            "recent_history": stock_pred.tail(10).to_dict(orient="records"),
        }
        (args.output_dir / f"asset_detail_{stock}.json").write_text(json.dumps(stock_payload, indent=2, ensure_ascii=False))

    daily_report = {
        "report_date": latest_date,
        "portfolio_summary": portfolio,
        "market_snapshot": latest[[
            col for col in [
                "Prediction_Date", "Stock", "Risk_Label", "Risk_Score", "Pred_Label",
                "Future_5D_Return", "Future_5D_Volatility", "Future_5D_MDD", "Return_Label", "Next_Return"
            ] if col in latest.columns
        ]].to_dict(orient="records"),
        "top_risk_assets": latest.sort_values("Risk_Score", ascending=False).head(3)[["Stock", "Risk_Score", "Pred_Label"]].to_dict(orient="records"),
    }
    (args.output_dir / "daily_report.json").write_text(json.dumps(daily_report, indent=2, ensure_ascii=False))

    portfolio_wrapped = {
        "as_of_date": latest_date,
        "analysis": portfolio,
    }
    (args.output_dir / "portfolio_analysis.json").write_text(json.dumps(portfolio_wrapped, indent=2, ensure_ascii=False))

    print(f"Saved demo JSON outputs to {args.output_dir}")


if __name__ == "__main__":
    main()
