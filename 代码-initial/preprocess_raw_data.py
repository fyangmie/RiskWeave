from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd


DEFAULT_STOCKS: Tuple[str, ...] = ("AAPL", "MSFT", "GOOGL", "AMZN", "TSLA")
FEATURE_COLUMNS: Tuple[str, ...] = (
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "Return",
    "SMA_5",
    "SMA_10",
    "RSI_14",
    "Volatility",
)


def load_universe_config(config_path: Optional[Path]) -> Dict[str, object]:
    if config_path is None:
        return {}
    config = json.loads(Path(config_path).read_text())
    if not isinstance(config, dict):
        raise ValueError(f"Universe config must be a JSON object: {config_path}")
    return config


def resolve_requested_stocks(args: argparse.Namespace, config: Dict[str, object]) -> Tuple[str, ...]:
    config_tickers = config.get("tickers") if config else None
    if config_tickers:
        return tuple(str(ticker) for ticker in config_tickers)
    return tuple(args.stocks)


def resolve_start_date(args: argparse.Namespace, config: Dict[str, object]) -> Optional[pd.Timestamp]:
    value = args.start_date or config.get("start_date") if config else args.start_date
    if not value:
        return None
    return pd.Timestamp(str(value))


def resolve_stock_csv_path(raw_data_dir: Path, stock: str) -> Path:
    direct_candidates = [
        raw_data_dir / f"{stock}_2016_2026.csv",
        raw_data_dir / f"{stock}_2010_2023.csv",
    ]
    for candidate in direct_candidates:
        if candidate.exists():
            return candidate

    matches = sorted(raw_data_dir.glob(f"{stock}_*.csv"))
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        return matches[-1]
    raise FileNotFoundError(f"Raw CSV not found for {stock} under {raw_data_dir}")


def parse_args() -> argparse.Namespace:
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent
    parser = argparse.ArgumentParser(description="Build grouped 60-dim windows with return and risk labels from raw Yahoo Finance CSV files.")
    parser.add_argument("--raw-data-dir", type=Path, default=repo_root / "raw_data")
    parser.add_argument("--output-path", type=Path, default=script_dir / "processed_stock_sequences.csv")
    parser.add_argument("--primitive-output-path", type=Path, default=script_dir / "primitive_daily_data.csv")
    parser.add_argument("--stocks-config", type=Path, default=None)
    parser.add_argument("--stocks", nargs="+", default=list(DEFAULT_STOCKS))
    parser.add_argument("--start-date", type=str, default=None)
    parser.add_argument("--window-size", type=int, default=30)
    parser.add_argument("--min-history", type=int, default=30)
    parser.add_argument("--train-ratio", type=float, default=0.7)
    parser.add_argument("--risk-vol-quantile", type=float, default=0.75)
    parser.add_argument("--risk-mdd-threshold", type=float, default=-0.05)
    return parser.parse_args()


def load_raw_stock_csv(csv_path: Path, stock: str, start_date: Optional[pd.Timestamp] = None) -> pd.DataFrame:
    raw = pd.read_csv(csv_path, header=[0, 1])
    raw.columns = [level_0 if str(level_0) != "Price" else "Date" for level_0, _ in raw.columns]
    raw = raw.loc[:, ~raw.columns.duplicated()].copy()
    expected = ["Date", "Open", "High", "Low", "Close", "Volume"]
    missing = [column for column in expected if column not in raw.columns]
    if missing:
        raise ValueError(f"{csv_path} is missing required columns: {missing}")

    frame = raw[expected].copy()
    frame = frame[frame["Date"].astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}")].copy()
    frame["Date"] = pd.to_datetime(frame["Date"], format="%Y-%m-%d")
    for column in expected[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["Stock"] = stock
    frame = frame.dropna(subset=["Date"]).sort_values("Date").reset_index(drop=True)
    if start_date is not None:
        frame = frame[frame["Date"] >= start_date].reset_index(drop=True)
    return frame


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gains = delta.clip(lower=0.0)
    losses = -delta.clip(upper=0.0)
    avg_gain = gains.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = losses.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def compute_future_5d_volatility(returns: pd.Series, horizon: int = 5) -> pd.Series:
    values = returns.to_numpy(dtype=np.float64)
    out = np.full(len(values), np.nan, dtype=np.float64)
    for idx in range(len(values)):
        future_slice = values[idx + 1 : idx + 1 + horizon]
        if len(future_slice) < horizon:
            continue
        out[idx] = float(np.nanstd(future_slice, ddof=0))
    return pd.Series(out, index=returns.index)


def compute_future_5d_mdd(close: pd.Series, horizon: int = 5) -> pd.Series:
    values = close.to_numpy(dtype=np.float64)
    out = np.full(len(values), np.nan, dtype=np.float64)
    for idx, current_close in enumerate(values):
        future_slice = values[idx + 1 : idx + 1 + horizon]
        if len(future_slice) < horizon or current_close == 0:
            continue
        worst_future = np.nanmin(future_slice)
        out[idx] = float(worst_future / current_close - 1.0)
    return pd.Series(out, index=close.index)


def compute_initial_features(frame: pd.DataFrame) -> pd.DataFrame:
    enriched = frame.copy()
    close = enriched["Close"]

    enriched["Return"] = close.pct_change().fillna(0.0)
    enriched["SMA_5"] = close.rolling(window=5, min_periods=1).mean()
    enriched["SMA_10"] = close.rolling(window=10, min_periods=1).mean()
    enriched["RSI_14"] = compute_rsi(close, period=14)
    enriched["Volatility"] = enriched["Return"].rolling(window=10, min_periods=1).std().fillna(0.0)
    enriched["Next_Return"] = close.shift(-1) / close - 1.0
    enriched["Label"] = (enriched["Next_Return"] > 0).astype(int)
    enriched["Return_Label"] = enriched["Label"]
    enriched["Future_5D_Return"] = close.shift(-5) / close - 1.0
    enriched["Future_5D_Volatility"] = compute_future_5d_volatility(enriched["Return"], horizon=5)
    enriched["Future_5D_MDD"] = compute_future_5d_mdd(close, horizon=5)
    enriched["Risk_Label"] = 0
    return enriched


def align_on_common_dates(stock_frames: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    common_dates = None
    for frame in stock_frames.values():
        frame_dates = set(frame["Date"].tolist())
        common_dates = frame_dates if common_dates is None else common_dates.intersection(frame_dates)

    if not common_dates:
        raise ValueError("No overlapping trading dates were found across all requested stocks.")

    aligned_dates = sorted(common_dates)
    aligned: Dict[str, pd.DataFrame] = {}
    for stock, frame in stock_frames.items():
        stock_frame = frame[frame["Date"].isin(aligned_dates)].copy()
        stock_frame = stock_frame.sort_values("Date").reset_index(drop=True)
        aligned[stock] = stock_frame
    return aligned


def compute_sample_level_thresholds(
    stock_frames: Dict[str, pd.DataFrame],
    stocks: Sequence[str],
    window_size: int,
    train_ratio: float,
    risk_vol_quantile: float,
    risk_mdd_threshold: float,
) -> Dict[str, float]:
    if not 0 < train_ratio < 1:
        raise ValueError("train-ratio must be between 0 and 1.")

    valid_length = min(len(stock_frames[stock]) for stock in stocks)
    if valid_length <= window_size + 5:
        raise ValueError("Not enough aligned rows to compute sample-level risk thresholds.")

    sample_rows = []
    frame0 = stock_frames[stocks[0]]
    for end_index in range(window_size - 1, valid_length - 5):
        prediction_date = frame0.iloc[end_index + 1]["Date"]
        future_horizon_end_date = frame0.iloc[end_index + 5]["Date"]
        sample_rows.append(
            {
                "end_index": end_index,
                "End_Date": frame0.iloc[end_index]["Date"],
                "Prediction_Date": prediction_date,
                "Future_Horizon_End_Date": future_horizon_end_date,
            }
        )

    samples = pd.DataFrame(sample_rows)
    if samples.empty:
        raise ValueError("No eligible samples were found for threshold estimation.")

    train_sample_count = max(1, int(len(samples) * train_ratio))
    train_cutoff_prediction_date = samples.iloc[train_sample_count - 1]["Prediction_Date"]

    threshold_rows = samples[samples["Future_Horizon_End_Date"] <= train_cutoff_prediction_date].copy()
    if threshold_rows.empty:
        raise ValueError("No training samples with fully-contained future 5-day horizon were found for threshold estimation.")

    threshold_end_indices = threshold_rows["end_index"].tolist()
    train_vol_values = []
    for stock in stocks:
        frame = stock_frames[stock]
        train_vol_values.append(frame.iloc[threshold_end_indices]["Future_5D_Volatility"].dropna().to_numpy())
    train_vol_values = np.concatenate(train_vol_values) if train_vol_values else np.array([], dtype=np.float64)
    vol_threshold = float(np.quantile(train_vol_values, risk_vol_quantile)) if len(train_vol_values) else 0.0

    return {
        "train_ratio": float(train_ratio),
        "risk_vol_quantile": float(risk_vol_quantile),
        "risk_vol_threshold": vol_threshold,
        "risk_mdd_threshold": float(risk_mdd_threshold),
        "train_sample_count": int(train_sample_count),
        "threshold_sample_count": int(len(threshold_rows)),
        "train_cutoff_prediction_date": pd.Timestamp(train_cutoff_prediction_date).strftime("%Y-%m-%d"),
    }


def apply_risk_labels(
    stock_frames: Dict[str, pd.DataFrame],
    stocks: Sequence[str],
    window_size: int,
    train_ratio: float,
    risk_vol_quantile: float,
    risk_mdd_threshold: float,
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, float]]:
    thresholds = compute_sample_level_thresholds(
        stock_frames=stock_frames,
        stocks=stocks,
        window_size=window_size,
        train_ratio=train_ratio,
        risk_vol_quantile=risk_vol_quantile,
        risk_mdd_threshold=risk_mdd_threshold,
    )

    labeled = {}
    for stock, frame in stock_frames.items():
        frame = frame.copy()
        high_vol = frame["Future_5D_Volatility"] >= thresholds["risk_vol_threshold"]
        deep_mdd = frame["Future_5D_MDD"] <= thresholds["risk_mdd_threshold"]
        frame["Risk_Label"] = (high_vol | deep_mdd).fillna(False).astype(int)
        labeled[stock] = frame
    return labeled, thresholds


def build_window_rows(stock_frames: Dict[str, pd.DataFrame], stocks: Sequence[str], window_size: int, min_history: int) -> pd.DataFrame:
    rows: List[Dict[str, object]] = []
    valid_length = min(len(stock_frames[stock]) for stock in stocks)
    if valid_length <= window_size:
        raise ValueError("Not enough aligned rows to create any sliding windows.")

    for end_index in range(window_size - 1, valid_length - 1):
        if end_index + 1 < min_history:
            continue
        start_index = end_index - window_size + 1
        start_date = stock_frames[stocks[0]].iloc[start_index]["Date"]
        end_date = stock_frames[stocks[0]].iloc[end_index]["Date"]
        prediction_date = stock_frames[stocks[0]].iloc[end_index + 1]["Date"]

        for stock in stocks:
            frame = stock_frames[stock]
            window = frame.iloc[start_index : end_index + 1]
            target_row = frame.iloc[end_index]
            next_return = float(target_row["Next_Return"])
            if np.isnan(next_return):
                continue

            sequence = window.loc[:, FEATURE_COLUMNS].astype(np.float32).to_numpy()
            sequence = np.nan_to_num(sequence, nan=0.0, posinf=0.0, neginf=0.0)
            rows.append(
                {
                    "Start_Date": start_date.strftime("%Y-%m-%d"),
                    "End_Date": end_date.strftime("%Y-%m-%d"),
                    "Prediction_Date": prediction_date.strftime("%Y-%m-%d"),
                    "Stock": stock,
                    "Sequence": json.dumps(sequence.tolist(), ensure_ascii=False),
                    "Label": int(target_row["Label"]),
                    "Return_Label": int(target_row["Return_Label"]),
                    "Risk_Label": int(target_row["Risk_Label"]),
                    "Next_Return": next_return,
                    "Future_5D_Return": float(target_row["Future_5D_Return"]) if pd.notna(target_row["Future_5D_Return"]) else np.nan,
                    "Future_5D_Volatility": float(target_row["Future_5D_Volatility"]) if pd.notna(target_row["Future_5D_Volatility"]) else np.nan,
                    "Future_5D_MDD": float(target_row["Future_5D_MDD"]) if pd.notna(target_row["Future_5D_MDD"]) else np.nan,
                }
            )
    dataset = pd.DataFrame(rows)
    if dataset.empty:
        raise ValueError("No rows were generated. Check alignment, history length, and window size.")
    return dataset


def build_primitive_rows(stock_frames: Dict[str, pd.DataFrame], stocks: Sequence[str]) -> pd.DataFrame:
    rows: List[Dict[str, object]] = []
    for stock in stocks:
        frame = stock_frames[stock]
        for _, row in frame.iterrows():
            next_return = row["Next_Return"]
            rows.append(
                {
                    "Date": row["Date"].strftime("%Y-%m-%d"),
                    "Stock": stock,
                    "Next_Return": 0.0 if pd.isna(next_return) else float(next_return),
                    "Label": int(row["Label"]),
                    "Return_Label": int(row["Return_Label"]),
                    "Risk_Label": int(row["Risk_Label"]),
                    "Future_5D_Return": float(row["Future_5D_Return"]) if pd.notna(row["Future_5D_Return"]) else np.nan,
                    "Future_5D_Volatility": float(row["Future_5D_Volatility"]) if pd.notna(row["Future_5D_Volatility"]) else np.nan,
                    "Future_5D_MDD": float(row["Future_5D_MDD"]) if pd.notna(row["Future_5D_MDD"]) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def summarize_dataset(dataset: pd.DataFrame, num_stocks: int, thresholds: Dict[str, float]) -> str:
    grouped = dataset.groupby("Start_Date")["Stock"].nunique()
    total_windows = int(grouped.shape[0])
    complete_windows = int((grouped == num_stocks).sum())
    return_positive_rate = float(dataset["Return_Label"].mean()) if not dataset.empty else float("nan")
    risk_positive_rate = float(dataset["Risk_Label"].mean()) if not dataset.empty else float("nan")
    return (
        f"rows={len(dataset)} windows={total_windows} complete_windows={complete_windows} "
        f"return_positive_rate={return_positive_rate:.4f} risk_positive_rate={risk_positive_rate:.4f} "
        f"risk_vol_threshold={thresholds['risk_vol_threshold']:.6f} risk_mdd_threshold={thresholds['risk_mdd_threshold']:.4f} "
        f"train_cutoff_prediction_date={thresholds['train_cutoff_prediction_date']} threshold_samples={thresholds['threshold_sample_count']}"
    )


def main() -> None:
    args = parse_args()
    universe_config = load_universe_config(args.stocks_config)
    requested_stocks = resolve_requested_stocks(args, universe_config)
    start_date = resolve_start_date(args, universe_config)

    stock_frames: Dict[str, pd.DataFrame] = {}
    for stock in requested_stocks:
        csv_path = resolve_stock_csv_path(args.raw_data_dir, stock)
        stock_frames[stock] = compute_initial_features(load_raw_stock_csv(csv_path, stock, start_date=start_date))

    aligned_frames = align_on_common_dates(stock_frames)
    labeled_frames, thresholds = apply_risk_labels(
        stock_frames=aligned_frames,
        stocks=requested_stocks,
        window_size=args.window_size,
        train_ratio=args.train_ratio,
        risk_vol_quantile=args.risk_vol_quantile,
        risk_mdd_threshold=args.risk_mdd_threshold,
    )
    dataset = build_window_rows(
        stock_frames=labeled_frames,
        stocks=requested_stocks,
        window_size=args.window_size,
        min_history=max(args.window_size, args.min_history),
    )
    primitive = build_primitive_rows(labeled_frames, requested_stocks)

    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(args.output_path, index=False)
    primitive.to_csv(args.primitive_output_path, index=False)

    print(f"Saved window dataset to {args.output_path}")
    print(f"Saved primitive dataset to {args.primitive_output_path}")
    print(f"Universe config: {args.stocks_config}")
    print(f"Requested stocks: {list(requested_stocks)}")
    start_date_text = start_date.strftime("%Y-%m-%d") if start_date is not None else "None"
    print(f"Start date filter: {start_date_text}")
    print(f"Feature columns: {list(FEATURE_COLUMNS)}")
    print(f"Risk thresholds (train-only, sample-level): {thresholds}")
    print(summarize_dataset(dataset, len(requested_stocks), thresholds))


if __name__ == "__main__":
    main()
