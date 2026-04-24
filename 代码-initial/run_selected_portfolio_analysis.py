from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd


DEFAULT_RESULT_DIR = Path(__file__).resolve().parent / "risk_universe_v1_outputs" / "evaluation_results"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "risk_universe_v1_outputs" / "interactive_analysis"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run deterministic selected-portfolio risk analysis from existing Universe v1 evaluation outputs."
    )
    parser.add_argument("--symbols", nargs="+", required=True, help="1 to 5 tickers from Universe v1")
    parser.add_argument("--weights", nargs="*", type=float, default=None, help="Optional weights matching symbols")
    parser.add_argument("--analysis-date", type=str, default=None, help="Optional Prediction_Date (YYYY-MM-DD)")
    parser.add_argument("--result-dir", type=Path, default=DEFAULT_RESULT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def sanitize(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, tuple):
        return [sanitize(v) for v in value]
    if isinstance(value, (np.floating, float)):
        if math.isnan(float(value)) or math.isinf(float(value)):
            return None
        return float(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if value is None:
        return None
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    return value


def classify_level(score: float) -> str:
    if score >= 0.67:
        return "High"
    if score >= 0.40:
        return "Medium"
    return "Low"


def risk_level_cn(level: str) -> str:
    return {"High": "高风险", "Medium": "中风险", "Low": "低风险"}.get(level, level)


def load_predictions(result_dir: Path) -> pd.DataFrame:
    path = result_dir / "predictions_with_meta.csv"
    if not path.exists():
        raise FileNotFoundError(f"Predictions file not found: {path}")
    df = pd.read_csv(path)
    required = {
        "Prediction_Date",
        "Start_Date",
        "End_Date",
        "Stock",
        "Risk_Label",
        "Risk_Score",
        "Pred_Label",
        "Future_5D_Return",
        "Future_5D_Volatility",
        "Future_5D_MDD",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Predictions file missing required columns: {sorted(missing)}")
    df["Prediction_Date"] = pd.to_datetime(df["Prediction_Date"])
    return df


def load_per_stock_metrics(result_dir: Path) -> pd.DataFrame:
    path = result_dir / "per_stock_risk_metrics.csv"
    if not path.exists():
        raise FileNotFoundError(f"Per-stock metrics file not found: {path}")
    return pd.read_csv(path)


def validate_symbols(symbols: Sequence[str], available: Sequence[str]) -> List[str]:
    cleaned = [symbol.upper().strip() for symbol in symbols if str(symbol).strip()]
    if not (1 <= len(cleaned) <= 5):
        raise ValueError(f"symbols must contain 1 to 5 tickers, got {len(cleaned)}")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("symbols contain duplicates")
    unavailable = [symbol for symbol in cleaned if symbol not in available]
    if unavailable:
        raise ValueError(f"symbols not found in Universe v1 outputs: {unavailable}")
    return cleaned


def resolve_weights(symbols: Sequence[str], weights: Optional[Sequence[float]]) -> Dict[str, float]:
    if len(symbols) == 1:
        return {symbols[0]: 1.0}
    if not weights:
        equal = 1.0 / len(symbols)
        return {symbol: equal for symbol in symbols}
    if len(weights) != len(symbols):
        raise ValueError(f"weights length must match symbols length ({len(symbols)}), got {len(weights)}")
    if any(weight < 0 for weight in weights):
        raise ValueError("weights must be non-negative")
    total = float(sum(weights))
    if total <= 0:
        raise ValueError("weights must sum to a positive value")
    normalized = [float(weight) / total for weight in weights]
    return {symbol: weight for symbol, weight in zip(symbols, normalized)}


def resolve_analysis_date(predictions: pd.DataFrame, symbols: Sequence[str], analysis_date: Optional[str]) -> pd.Timestamp:
    selected = predictions[predictions["Stock"].isin(symbols)].copy()
    counts = selected.groupby("Prediction_Date")["Stock"].nunique().sort_index()
    valid_dates = counts[counts == len(symbols)].index
    if len(valid_dates) == 0:
        raise ValueError("No analysis date contains all selected symbols")
    if analysis_date is None:
        return valid_dates.max()
    target = pd.Timestamp(analysis_date)
    if target not in valid_dates:
        raise ValueError(
            f"analysis_date {analysis_date} does not contain all selected symbols; latest valid date is {valid_dates.max().strftime('%Y-%m-%d')}"
        )
    return target


def build_relation_matrix(history: pd.DataFrame, symbols: Sequence[str]) -> pd.DataFrame:
    pivot = history.pivot_table(index="Prediction_Date", columns="Stock", values="Risk_Score", aggfunc="mean")
    pivot = pivot.reindex(columns=symbols)
    if pivot.shape[0] < 2:
        return pd.DataFrame(np.eye(len(symbols)), index=symbols, columns=symbols)
    corr = pivot.corr().fillna(0.0)
    values = corr.to_numpy(copy=True)
    np.fill_diagonal(values, 1.0)
    return pd.DataFrame(values, index=corr.index, columns=corr.columns)


def explanation_tags(row: Dict[str, object]) -> List[str]:
    tags: List[str] = []
    score = float(row.get("Risk_Score") or 0.0)
    if score >= 0.67:
        tags.append("模型判定为高风险状态")
    elif score >= 0.40:
        tags.append("模型判定为中风险状态")
    else:
        tags.append("模型判定为低风险状态")
    vol = row.get("Future_5D_Volatility")
    mdd = row.get("Future_5D_MDD")
    if vol is not None and not pd.isna(vol):
        if float(vol) >= 0.03:
            tags.append("未来五日波动放大明显")
        elif float(vol) >= 0.02:
            tags.append("未来五日波动偏高")
    if mdd is not None and not pd.isna(mdd):
        if float(mdd) <= -0.05:
            tags.append("未来五日最大回撤风险较深")
        elif float(mdd) <= -0.03:
            tags.append("未来五日回撤压力偏高")
    if not tags:
        tags.append("当前无显著异常风险标签")
    return tags


def build_single_asset_payload(
    symbol: str,
    analysis_date: pd.Timestamp,
    latest_row: pd.Series,
    history: pd.DataFrame,
    per_stock_metrics: pd.DataFrame,
) -> Dict[str, object]:
    metrics = per_stock_metrics[per_stock_metrics["Stock"] == symbol]
    latest_dict = sanitize(latest_row.to_dict())
    level = classify_level(float(latest_row["Risk_Score"]))
    summary_text = (
        f"{symbol} 在 {analysis_date.strftime('%Y-%m-%d')} 的风险评分为 {float(latest_row['Risk_Score']):.3f}，"
        f"对应{risk_level_cn(level)}。该结果用于单资产风险观察，不构成交易建议。"
    )
    payload = {
        "mode": "single_asset",
        "symbol": symbol,
        "analysis_date": analysis_date.strftime("%Y-%m-%d"),
        "weight": 1.0,
        "current_risk_score": float(latest_row["Risk_Score"]),
        "current_risk_level": level,
        "current_risk_level_cn": risk_level_cn(level),
        "current_pred_label": int(latest_row["Pred_Label"]),
        "current_true_label": int(latest_row["Risk_Label"]),
        "latest_prediction": latest_dict,
        "recent_risk_history": sanitize(history.tail(10).to_dict(orient="records")),
        "per_stock_metrics": sanitize(metrics.iloc[0].to_dict() if not metrics.empty else {}),
        "explanation_tags": explanation_tags(latest_dict),
        "summary_text": summary_text,
    }
    return sanitize(payload)


def build_portfolio_payload(
    symbols: Sequence[str],
    weights: Dict[str, float],
    analysis_date: pd.Timestamp,
    latest_rows: pd.DataFrame,
    history: pd.DataFrame,
) -> Dict[str, object]:
    relation = build_relation_matrix(history, symbols)
    avg_abs_corr = {}
    for stock in symbols:
        peers = relation.loc[stock].drop(index=stock, errors="ignore")
        avg_abs_corr[stock] = float(peers.abs().mean()) if not peers.empty else 0.0

    contributions = []
    raw_contrib = []
    for stock in symbols:
        row = latest_rows[latest_rows["Stock"] == stock].iloc[0]
        weight = float(weights[stock])
        score = float(row["Risk_Score"])
        corr_mult = 1.0 + avg_abs_corr.get(stock, 0.0)
        contrib = weight * score * corr_mult
        raw_contrib.append(contrib)
        contributions.append(
            {
                "stock": stock,
                "weight": weight,
                "risk_score": score,
                "risk_level": classify_level(score),
                "pred_label": int(row["Pred_Label"]),
                "true_label": int(row["Risk_Label"]),
                "future_5d_return": sanitize(row.get("Future_5D_Return")),
                "future_5d_volatility": sanitize(row.get("Future_5D_Volatility")),
                "future_5d_mdd": sanitize(row.get("Future_5D_MDD")),
                "avg_abs_corr": avg_abs_corr.get(stock, 0.0),
                "raw_contribution": contrib,
            }
        )

    raw_total = float(sum(raw_contrib))
    for item in contributions:
        item["risk_contribution"] = float(item["raw_contribution"] / raw_total) if raw_total > 0 else 0.0
        item.pop("raw_contribution", None)

    weighted_score = float(sum(weights[s] * float(latest_rows[latest_rows["Stock"] == s].iloc[0]["Risk_Score"]) for s in symbols))
    diversification_penalty = float(sum(weights[s] * avg_abs_corr.get(s, 0.0) for s in symbols))
    concentration_score = float(sum(weight ** 2 for weight in weights.values()))
    portfolio_risk_score = min(1.0, weighted_score * (1.0 + 0.35 * diversification_penalty))
    portfolio_risk_level = classify_level(portfolio_risk_score)
    concentration_warning = concentration_score >= 0.30

    suggested_actions: List[str] = []
    if portfolio_risk_level == "High":
        suggested_actions.extend([
            "优先检查高贡献资产，必要时下调风险暴露。",
            "提高组合复盘频率，关注波动和回撤扩张。",
        ])
    elif portfolio_risk_level == "Medium":
        suggested_actions.extend([
            "保持观察池监控，重点跟踪高风险评分资产。",
            "若组合过于集中，可考虑适度分散权重。",
        ])
    else:
        suggested_actions.append("当前组合风险整体可控，继续跟踪市场状态变化。")
    if concentration_warning:
        suggested_actions.append("组合集中度偏高，建议降低单一资产权重集中。")

    summary_text = (
        f"所选 {len(symbols)} 支资产在 {analysis_date.strftime('%Y-%m-%d')} 的组合风险评分为 {portfolio_risk_score:.3f}，"
        f"对应{risk_level_cn(portfolio_risk_level)}。"
        f"其中最高风险贡献资产为 {max(contributions, key=lambda x: x['risk_contribution'])['stock']}。"
    )

    payload = {
        "mode": "portfolio",
        "analysis_date": analysis_date.strftime("%Y-%m-%d"),
        "selected_symbols": list(symbols),
        "weights": sanitize(weights),
        "portfolio_risk_score": portfolio_risk_score,
        "portfolio_risk_level": portfolio_risk_level,
        "portfolio_risk_level_cn": risk_level_cn(portfolio_risk_level),
        "weighted_average_risk_score": weighted_score,
        "diversification_penalty": diversification_penalty,
        "concentration_score": concentration_score,
        "concentration_warning": concentration_warning,
        "risk_contribution_by_asset": sanitize(contributions),
        "relation_matrix": sanitize(relation.reset_index().rename(columns={"index": "Stock"}).to_dict(orient="records")),
        "suggested_actions": suggested_actions,
        "summary_text": summary_text,
    }
    return sanitize(payload)


def build_market_snapshot(latest_rows: pd.DataFrame, symbols: Sequence[str]) -> Dict[str, object]:
    ordered = latest_rows.set_index("Stock").loc[list(symbols)].reset_index()
    return sanitize(
        {
            "analysis_date": ordered.iloc[0]["Prediction_Date"],
            "selected_symbols": list(symbols),
            "asset_count": int(len(ordered)),
            "rows": ordered.to_dict(orient="records"),
        }
    )


def build_report(
    mode: str,
    analysis_date: pd.Timestamp,
    symbols: Sequence[str],
    snapshot: Dict[str, object],
    selected_asset: Optional[Dict[str, object]] = None,
    selected_portfolio: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    report = {
        "report_date": analysis_date.strftime("%Y-%m-%d"),
        "mode": mode,
        "selected_symbols": list(symbols),
        "market_snapshot": snapshot,
    }
    if mode == "single_asset":
        report["asset_summary"] = selected_asset
        report["summary_text"] = selected_asset["summary_text"]
    else:
        report["portfolio_summary"] = selected_portfolio
        report["summary_text"] = selected_portfolio["summary_text"]
    return sanitize(report)


def main() -> None:
    args = parse_args()
    predictions = load_predictions(args.result_dir)
    per_stock_metrics = load_per_stock_metrics(args.result_dir)

    available_stocks = sorted(predictions["Stock"].unique().tolist())
    symbols = validate_symbols(args.symbols, available_stocks)
    weights = resolve_weights(symbols, args.weights)
    analysis_date = resolve_analysis_date(predictions, symbols, args.analysis_date)

    history = predictions[(predictions["Stock"].isin(symbols)) & (predictions["Prediction_Date"] <= analysis_date)].copy()
    latest_rows = history[history["Prediction_Date"] == analysis_date].copy().sort_values("Stock")
    if latest_rows["Stock"].nunique() != len(symbols):
        raise ValueError("Selected symbols are incomplete on the resolved analysis_date")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    request_payload = sanitize(
        {
            "symbols": list(symbols),
            "weights": weights,
            "analysis_date": analysis_date.strftime("%Y-%m-%d"),
            "mode": "single_asset" if len(symbols) == 1 else "portfolio",
            "result_dir": str(args.result_dir),
        }
    )
    (args.output_dir / "request_payload.json").write_text(json.dumps(request_payload, indent=2, ensure_ascii=False))

    selected_market_snapshot = build_market_snapshot(latest_rows, symbols)
    (args.output_dir / "selected_market_snapshot.json").write_text(
        json.dumps(selected_market_snapshot, indent=2, ensure_ascii=False)
    )

    asset_path = args.output_dir / 'selected_asset_analysis.json'
    portfolio_path = args.output_dir / 'selected_portfolio_analysis.json'

    if len(symbols) == 1:
        if portfolio_path.exists():
            portfolio_path.unlink()
        symbol = symbols[0]
        asset_payload = build_single_asset_payload(
            symbol=symbol,
            analysis_date=analysis_date,
            latest_row=latest_rows.iloc[0],
            history=history[history["Stock"] == symbol].sort_values("Prediction_Date"),
            per_stock_metrics=per_stock_metrics,
        )
        asset_path.write_text(json.dumps(asset_payload, indent=2, ensure_ascii=False))
        report = build_report(
            mode="single_asset",
            analysis_date=analysis_date,
            symbols=symbols,
            snapshot=selected_market_snapshot,
            selected_asset=asset_payload,
        )
    else:
        if asset_path.exists():
            asset_path.unlink()
        portfolio_payload = build_portfolio_payload(
            symbols=symbols,
            weights=weights,
            analysis_date=analysis_date,
            latest_rows=latest_rows,
            history=history,
        )
        portfolio_path.write_text(json.dumps(portfolio_payload, indent=2, ensure_ascii=False))
        report = build_report(
            mode="portfolio",
            analysis_date=analysis_date,
            symbols=symbols,
            snapshot=selected_market_snapshot,
            selected_portfolio=portfolio_payload,
        )

    (args.output_dir / "selected_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved selected analysis outputs to {args.output_dir}")


if __name__ == "__main__":
    main()
