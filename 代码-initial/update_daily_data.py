from __future__ import annotations

import argparse
import json
import math
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Refresh latest runtime outputs for the local risk platform MVP.")
    parser.add_argument("--stocks-config", type=Path, default=script_dir / "configs" / "ticker_universe_v1.json")
    parser.add_argument("--raw-data-dir", type=Path, default=script_dir.parent / "raw_data" / "universe_v1")
    parser.add_argument("--processed-path", type=Path, default=script_dir / "processed_stock_sequences_universe_v1.csv")
    parser.add_argument("--primitive-path", type=Path, default=script_dir / "primitive_daily_data_universe_v1.csv")
    parser.add_argument("--result-dir", type=Path, default=script_dir / "risk_universe_v1_outputs" / "evaluation_results")
    parser.add_argument("--interactive-dir", type=Path, default=script_dir / "risk_universe_v1_outputs" / "interactive_analysis")
    parser.add_argument("--latest-runtime-dir", type=Path, default=script_dir / "risk_universe_v1_outputs" / "latest_runtime")
    parser.add_argument("--train-ratio", type=float, default=0.7)
    parser.add_argument("--risk-vol-quantile", type=float, default=0.75)
    parser.add_argument("--risk-mdd-threshold", type=float, default=-0.05)
    parser.add_argument("--rerun-preprocess", action="store_true")
    parser.add_argument("--skip-interactive-sync", action="store_true")
    return parser.parse_args()


def sanitize(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, tuple):
        return [sanitize(v) for v in value]
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if value is None:
        return None
    return value


def read_json(path: Path) -> Any:
    text = path.read_text()
    sanitized = text.replace("NaN", "null").replace("Infinity", "null").replace("-null", "null")
    return sanitize(json.loads(sanitized))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sanitize(payload), indent=2, ensure_ascii=False))


def format_percent(value: Any, digits: int = 1) -> str:
    if value is None:
        return "未来窗口未闭合"
    return f"{float(value) * 100:.{digits}f}%"


def format_signed_percent(value: Any, digits: int = 2) -> str:
    if value is None:
        return "未来窗口未闭合"
    number = float(value)
    sign = "+" if number > 0 else ""
    return f"{sign}{number * 100:.{digits}f}%"


def enrich_future_window_fields(row: dict[str, Any]) -> dict[str, Any]:
    row = dict(row)
    future_fields = [row.get("Future_5D_Return"), row.get("Future_5D_Volatility"), row.get("Future_5D_MDD")]
    closed = any(value is not None for value in future_fields)
    row["Validation_Status"] = "暂无可验证结果" if closed else "未来窗口未闭合"
    row["Future_5D_Return_Display"] = format_signed_percent(row.get("Future_5D_Return"))
    row["Future_5D_Volatility_Display"] = format_percent(row.get("Future_5D_Volatility"))
    row["Future_5D_MDD_Display"] = format_signed_percent(row.get("Future_5D_MDD"))
    return row


def load_config_symbols(config_path: Path) -> list[str]:
    if not config_path.exists():
        raise FileNotFoundError(f"Universe config not found: {config_path}")
    config = json.loads(config_path.read_text())
    tickers = config.get("tickers") or config.get("symbols") or []
    if not tickers:
        raise ValueError(f"No tickers found in config: {config_path}")
    return [str(item).upper() for item in tickers]


def verify_raw_data(raw_dir: Path, symbols: list[str]) -> list[str]:
    missing: list[str] = []
    for symbol in symbols:
        candidates = list(raw_dir.glob(f"{symbol}_*.csv"))
        if not candidates:
            missing.append(symbol)
    return missing


def maybe_rerun_preprocess(args: argparse.Namespace) -> None:
    needs = args.rerun_preprocess or not args.processed_path.exists() or not args.primitive_path.exists()
    if not needs:
        return
    cmd = [
        "python",
        str(Path(__file__).resolve().parent / "preprocess_raw_data.py"),
        "--stocks-config",
        str(args.stocks_config),
        "--raw-data-dir",
        str(args.raw_data_dir),
        "--start-date",
        "2016-01-01",
        "--output-path",
        str(args.processed_path),
        "--primitive-output-path",
        str(args.primitive_path),
        "--train-ratio",
        str(args.train_ratio),
        "--risk-vol-quantile",
        str(args.risk_vol_quantile),
        "--risk-mdd-threshold",
        str(args.risk_mdd_threshold),
    ]
    subprocess.run(cmd, check=True, cwd=Path(__file__).resolve().parent.parent)


def ensure_base_runtime_exports(args: argparse.Namespace) -> Path:
    latest_dir = args.latest_runtime_dir
    latest_dir.mkdir(parents=True, exist_ok=True)
    portfolio_source = latest_dir / "_portfolio_analysis_source.json"

    subprocess.run(
        [
            "python",
            str(Path(__file__).resolve().parent / "build_portfolio_analysis.py"),
            "--result-dir",
            str(args.result_dir),
            "--output-json",
            str(portfolio_source),
            "--output-csv",
            str(latest_dir / "portfolio_analysis.csv"),
            "--relation-csv",
            str(latest_dir / "relation_matrix.csv"),
        ],
        check=True,
        cwd=Path(__file__).resolve().parent.parent,
    )

    subprocess.run(
        [
            "python",
            str(Path(__file__).resolve().parent / "export_demo_json.py"),
            "--result-dir",
            str(args.result_dir),
            "--output-dir",
            str(latest_dir),
            "--portfolio-json",
            str(portfolio_source),
        ],
        check=True,
        cwd=Path(__file__).resolve().parent.parent,
    )
    return portfolio_source


def add_summary_texts(latest_dir: Path) -> None:
    market = read_json(latest_dir / "market_overview.json")
    report = read_json(latest_dir / "daily_report.json")
    portfolio = read_json(latest_dir / "portfolio_analysis.json")

    summary = market.get("model_summary", {})
    tracked = market.get("tracked_assets", [])
    top_assets = report.get("top_risk_assets", [])
    portfolio_analysis = portfolio.get("analysis", {})

    market["platform_summary_text"] = (
        f"截至 {market.get('as_of_date', '最新交易日')}，平台已覆盖 {len(tracked)} 支资产。"
        f"当前风险识别 AUC 为 {float(summary.get('AUC', 0.0)):.3f}，"
        f"F1 为 {float(summary.get('F1', 0.0)):.3f}。"
        f"重点关注资产包括 {', '.join(item.get('Stock', '') for item in top_assets[:3] if item.get('Stock')) or '暂无'}。"
    )

    portfolio_analysis["summary_text"] = portfolio_analysis.get("summary_text") or (
        f"当前默认组合风险评分为 {float(portfolio_analysis.get('portfolio_risk_score', 0.0)):.3f}，"
        f"对应{ {'High':'高风险','Medium':'中风险','Low':'低风险'}.get(portfolio_analysis.get('portfolio_risk_level'), '未知风险') }。"
        f"系统建议以高风险贡献资产为优先观察对象。"
    )
    portfolio["analysis"] = portfolio_analysis

    report["summary_text"] = (
        f"日报日期 {report.get('report_date', '最新')}。"
        f"当前默认组合风险等级为 { {'High':'高风险','Medium':'中风险','Low':'低风险'}.get(portfolio_analysis.get('portfolio_risk_level'), '未知风险') }，"
        f"风险评分 {float(portfolio_analysis.get('portfolio_risk_score', 0.0)):.3f}。"
        f"若未来窗口尚未闭合，则页面会标记为“未来窗口未闭合”或“暂无可验证结果”。"
    )

    write_json(latest_dir / "market_overview.json", market)
    write_json(latest_dir / "portfolio_analysis.json", portfolio)
    write_json(latest_dir / "daily_report.json", report)

    for asset_path in latest_dir.glob("asset_detail_*.json"):
        asset = read_json(asset_path)
        latest_prediction = enrich_future_window_fields(asset.get("latest_prediction", {}))
        recent_history = [enrich_future_window_fields(item) for item in asset.get("recent_history", [])]
        level_map = {"High": "高风险", "Medium": "中风险", "Low": "低风险"}
        asset["latest_prediction"] = latest_prediction
        asset["recent_history"] = recent_history
        asset["summary_text"] = (
            f"{asset.get('symbol', '该资产')} 最新风险等级为 {level_map.get(asset.get('risk_level'), '未知风险')}，"
            f"风险评分 {float(asset.get('latest_prediction', {}).get('Risk_Score', 0.0)):.3f}。"
            f"若未来五日窗口尚未闭合，则当前页面将显示“未来窗口未闭合”。"
        )
        write_json(asset_path, asset)


def sync_latest_selected(interactive_dir: Path, latest_dir: Path) -> None:
    if not interactive_dir.exists():
        return
    names = [
        "request_payload.json",
        "selected_market_snapshot.json",
        "selected_asset_analysis.json",
        "selected_portfolio_analysis.json",
        "selected_report.json",
    ]
    synced = []
    for name in names:
        src = interactive_dir / name
        dest = latest_dir / f"latest_{name}"
        if src.exists():
            payload = read_json(src)
            if name in {"selected_market_snapshot.json", "selected_asset_analysis.json", "selected_portfolio_analysis.json", "selected_report.json"}:
                if isinstance(payload, dict):
                    if "rows" in payload and isinstance(payload["rows"], list):
                        payload["rows"] = [enrich_future_window_fields(item) for item in payload["rows"]]
                    if "latest_prediction" in payload and isinstance(payload["latest_prediction"], dict):
                        payload["latest_prediction"] = enrich_future_window_fields(payload["latest_prediction"])
                    if "recent_risk_history" in payload and isinstance(payload["recent_risk_history"], list):
                        payload["recent_risk_history"] = [enrich_future_window_fields(item) for item in payload["recent_risk_history"]]
                    if "market_snapshot" in payload and isinstance(payload["market_snapshot"], dict):
                        rows = payload["market_snapshot"].get("rows", [])
                        payload["market_snapshot"]["rows"] = [enrich_future_window_fields(item) for item in rows]
            write_json(dest, payload)
            synced.append(dest.name)

    if (latest_dir / "latest_selected_report.json").exists():
        report = read_json(latest_dir / "latest_selected_report.json")
        summary = {
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": report.get("mode"),
            "selected_symbols": report.get("selected_symbols", []),
            "summary_text": report.get("summary_text", "暂无最新交互分析结果。"),
        }
        write_json(latest_dir / "latest_selected_summary.json", summary)


def write_runtime_manifest(args: argparse.Namespace, symbols: list[str], latest_dir: Path) -> None:
    manifest = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stocks_config": str(args.stocks_config),
        "raw_data_dir": str(args.raw_data_dir),
        "result_dir": str(args.result_dir),
        "latest_runtime_dir": str(latest_dir),
        "tracked_symbols": symbols,
        "interactive_sync_enabled": not args.skip_interactive_sync,
    }
    write_json(latest_dir / "runtime_manifest.json", manifest)


def main() -> None:
    args = parse_args()
    symbols = load_config_symbols(args.stocks_config)
    missing = verify_raw_data(args.raw_data_dir, symbols)
    if missing:
        raise FileNotFoundError(f"Missing raw CSV files for: {missing}")

    maybe_rerun_preprocess(args)
    latest_dir = args.latest_runtime_dir
    ensure_base_runtime_exports(args)
    add_summary_texts(latest_dir)
    if not args.skip_interactive_sync:
        sync_latest_selected(args.interactive_dir, latest_dir)
    write_runtime_manifest(args, symbols, latest_dir)
    print(f"Updated latest runtime outputs at {latest_dir}")


if __name__ == "__main__":
    main()
