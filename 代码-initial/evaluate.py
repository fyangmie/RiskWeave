import argparse
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import torch
from torch.utils.data import DataLoader
from tqdm import tqdm

from dataset import StockSequenceDataset
from model import AdvancedMultiStockAttention


PRIMARY_CONFIG_NAME = "Full Model"


def parse_args():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Evaluate the grouped risk-state model and export risk-focused artifacts.")
    parser.add_argument("--data-path", type=Path, default=script_dir / "processed_stock_sequences.csv")
    parser.add_argument("--output-root", type=Path, default=script_dir / "test_outputs")
    parser.add_argument("--result-dir", type=Path, default=script_dir / "test_outputs" / "evaluation_results")
    parser.add_argument("--checkpoint-path", type=Path, default=None)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--disable-graph", action="store_true")
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--label-col", type=str, default="Risk_Label")
    return parser.parse_args()


def accuracy_score(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    return float(np.mean(y_true == y_pred)) if len(y_true) else 0.0


def precision_recall_f1(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    tp = np.sum((y_true == 1) & (y_pred == 1))
    fp = np.sum((y_true == 0) & (y_pred == 1))
    fn = np.sum((y_true == 1) & (y_pred == 0))
    precision = tp / (tp + fp) if tp + fp > 0 else 0.0
    recall = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
    return float(precision), float(recall), float(f1)


def roc_auc_score_manual(y_true, y_score):
    y_true = np.asarray(y_true).astype(int)
    y_score = np.asarray(y_score, dtype=np.float64)
    if len(np.unique(y_true)) < 2:
        return 0.5
    order = np.argsort(y_score)[::-1]
    y_true = y_true[order]
    num_pos = np.sum(y_true)
    num_neg = len(y_true) - num_pos
    tp = fp = 0.0
    prev_tpr = prev_fpr = auc = 0.0
    for label in y_true:
        if label == 1:
            tp += 1.0
        else:
            fp += 1.0
        tpr = tp / num_pos if num_pos > 0 else 0.0
        fpr = fp / num_neg if num_neg > 0 else 0.0
        auc += (fpr - prev_fpr) * (tpr + prev_tpr) / 2.0
        prev_tpr, prev_fpr = tpr, fpr
    return float(auc)


def precision_recall_curve_manual(y_true, y_score):
    y_true = np.asarray(y_true).astype(int)
    y_score = np.asarray(y_score, dtype=np.float64)
    thresholds = np.unique(np.round(y_score, 6))[::-1]
    if thresholds.size == 0:
        return np.array([1.0]), np.array([0.0]), np.array([])
    precisions = []
    recalls = []
    for thr in thresholds:
        preds = (y_score >= thr).astype(int)
        precision, recall, _ = precision_recall_f1(y_true, preds)
        precisions.append(precision)
        recalls.append(recall)
    return np.asarray(precisions), np.asarray(recalls), thresholds


def compute_appendix_return_metrics(returns: pd.Series):
    returns = returns.astype(float)
    mean_ret = returns.mean()
    std_ret = returns.std()
    sharpe = mean_ret / std_ret * math.sqrt(252) if std_ret > 0 else 0.0
    cum_curve = (1 + returns).cumprod()
    peak = cum_curve.cummax()
    drawdown = cum_curve / (peak + 1e-8) - 1
    max_drawdown = float(drawdown.min()) if not drawdown.empty else 0.0
    calmar = mean_ret * 252 / abs(max_drawdown) if max_drawdown != 0 else 0.0
    return float(sharpe), max_drawdown, float(calmar)


def create_model(model_path: Path, device: torch.device, num_stocks: int, disable_graph: bool = False):
    model = AdvancedMultiStockAttention(
        seq_len=30,
        num_stocks=num_stocks,
        feature_dim=60,
        embed_dim=256,
        num_heads=8,
        num_layers=3,
        dropout=0.2,
        sparsity=0.05,
        fft_components=5,
        graph_hidden_dim=128,
        use_contrastive=True,
        use_graph=not disable_graph,
    ).to(device)

    decision_threshold = 0.5
    checkpoint = torch.load(model_path, map_location=device)
    if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
        model.load_state_dict(checkpoint["state_dict"], strict=False)
        decision_threshold = float(checkpoint.get("decision_threshold", 0.5))
    else:
        model.load_state_dict(checkpoint, strict=False)
    return model, decision_threshold


def assign_risk_groups(scores: pd.Series):
    if scores.empty:
        return pd.Series(dtype="object")
    ranks = scores.rank(method="first", pct=True)
    groups = pd.cut(
        ranks,
        bins=[0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0],
        labels=["Low", "Medium", "High"],
        include_lowest=True,
    )
    return groups.astype(str)


def build_group_stats(df: pd.DataFrame):
    rows = []
    for group_name in ["Low", "Medium", "High"]:
        grp = df[df["Risk_Group"] == group_name]
        if grp.empty:
            rows.append(
                {
                    "Risk_Group": group_name,
                    "Count": 0,
                    "Risk_Hit_Rate": 0.0,
                    "Mean_Risk_Score": 0.0,
                    "Mean_Future_5D_Volatility": 0.0,
                    "Median_Future_5D_Volatility": 0.0,
                    "Mean_Future_5D_MDD": 0.0,
                    "Median_Future_5D_MDD": 0.0,
                    "Mean_Future_5D_Return": 0.0,
                    "Mean_Next_Return": 0.0,
                }
            )
            continue
        rows.append(
            {
                "Risk_Group": group_name,
                "Count": int(len(grp)),
                "Risk_Hit_Rate": float(grp["Risk_Label"].mean()),
                "Mean_Risk_Score": float(grp["Risk_Score"].mean()),
                "Mean_Future_5D_Volatility": float(grp["Future_5D_Volatility"].mean()),
                "Median_Future_5D_Volatility": float(grp["Future_5D_Volatility"].median()),
                "Mean_Future_5D_MDD": float(grp["Future_5D_MDD"].mean()),
                "Median_Future_5D_MDD": float(grp["Future_5D_MDD"].median()),
                "Mean_Future_5D_Return": float(grp["Future_5D_Return"].mean()),
                "Mean_Next_Return": float(grp["Next_Return"].mean()) if "Next_Return" in grp.columns else 0.0,
            }
        )
    return pd.DataFrame(rows)


def build_topk_hits(df: pd.DataFrame):
    rows = []
    ranked = df.sort_values("Risk_Score", ascending=False).reset_index(drop=True)
    for frac in [0.05, 0.10, 0.20]:
        k = max(1, int(len(ranked) * frac)) if len(ranked) else 0
        topk = ranked.head(k)
        rows.append(
            {
                "TopK_Fraction": frac,
                "TopK_Count": int(len(topk)),
                "Risk_Hit_Rate": float(topk["Risk_Label"].mean()) if len(topk) else 0.0,
                "Mean_Risk_Score": float(topk["Risk_Score"].mean()) if len(topk) else 0.0,
                "Mean_Future_5D_Volatility": float(topk["Future_5D_Volatility"].mean()) if len(topk) else 0.0,
                "Mean_Future_5D_MDD": float(topk["Future_5D_MDD"].mean()) if len(topk) else 0.0,
                "Mean_Future_5D_Return": float(topk["Future_5D_Return"].mean()) if len(topk) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def build_per_stock_metrics(df: pd.DataFrame):
    rows = []
    for stock, grp in df.groupby("Stock"):
        labels = grp["Risk_Label"].to_numpy(dtype=int)
        preds = grp["Pred_Label"].to_numpy(dtype=int)
        logits = grp["Risk_Logit"].to_numpy(dtype=float)
        acc = accuracy_score(labels, preds)
        precision, recall, f1 = precision_recall_f1(labels, preds)
        auc = roc_auc_score_manual(labels, logits)
        high_grp = grp[grp["Risk_Group"] == "High"]
        rows.append(
            {
                "Stock": stock,
                "Count": int(len(grp)),
                "Positive_Rate": float(grp["Risk_Label"].mean()),
                "Acc": acc,
                "Precision": precision,
                "Recall": recall,
                "F1": f1,
                "AUC": auc,
                "HighRisk_Hit_Rate": float(high_grp["Risk_Label"].mean()) if len(high_grp) else 0.0,
                "HighRisk_Count": int(len(high_grp)),
                "Mean_Future_5D_Volatility": float(grp["Future_5D_Volatility"].mean()),
                "Mean_Future_5D_MDD": float(grp["Future_5D_MDD"].mean()),
                "Mean_Future_5D_Return": float(grp["Future_5D_Return"].mean()),
            }
        )
    return pd.DataFrame(rows).sort_values("Stock").reset_index(drop=True)


def plot_confusion_matrix(labels, preds, save_path: Path):
    cm = np.array(
        [
            [np.sum((labels == 0) & (preds == 0)), np.sum((labels == 0) & (preds == 1))],
            [np.sum((labels == 1) & (preds == 0)), np.sum((labels == 1) & (preds == 1))],
        ]
    )
    fig, ax = plt.subplots(figsize=(5, 4))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax)
    ax.set_title("Risk Confusion Matrix")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_roc_curve(labels, logits, auc, save_path: Path):
    labels = np.asarray(labels).astype(int)
    logits = np.asarray(logits)
    order = np.argsort(logits)[::-1]
    sorted_labels = labels[order]
    pos = np.sum(sorted_labels)
    neg = len(sorted_labels) - pos
    tprs = [0.0]
    fprs = [0.0]
    tp = fp = 0.0
    for label in sorted_labels:
        if label == 1:
            tp += 1
        else:
            fp += 1
        tprs.append(tp / pos if pos > 0 else 0.0)
        fprs.append(fp / neg if neg > 0 else 0.0)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.plot(fprs, tprs, color="tab:blue", label=f"AUC={auc:.4f}")
    ax.plot([0, 1], [0, 1], "k--", linewidth=1)
    ax.set_title("ROC Curve")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_pr_curve(labels, scores, save_path: Path):
    precisions, recalls, _ = precision_recall_curve_manual(labels, scores)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.plot(recalls, precisions, color="tab:orange")
    ax.set_title("Precision-Recall Curve")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_risk_group_barplot(group_stats: pd.DataFrame, save_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    sns.barplot(data=group_stats, x="Risk_Group", y="Mean_Future_5D_Volatility", order=["Low", "Medium", "High"], ax=axes[0], palette="Blues")
    axes[0].set_title("Future 5D Volatility by Risk Group")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("Mean Volatility")

    sns.barplot(data=group_stats, x="Risk_Group", y="Mean_Future_5D_MDD", order=["Low", "Medium", "High"], ax=axes[1], palette="Reds_r")
    axes[1].set_title("Future 5D MDD by Risk Group")
    axes[1].set_xlabel("")
    axes[1].set_ylabel("Mean MDD")

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def evaluate_model(model, test_loader, device):
    model.eval()
    all_logits = []
    all_labels = []
    with torch.no_grad():
        for seq, label, _meta in tqdm(test_loader, desc="Evaluating risk-state model"):
            seq = seq.to(device)
            outputs = model(seq)
            logits = outputs[0] if isinstance(outputs, tuple) else outputs
            all_logits.append(logits.detach().cpu().numpy().reshape(-1))
            all_labels.append(label.detach().cpu().numpy().reshape(-1))
    logits = np.concatenate(all_logits) if all_logits else np.array([])
    labels = np.concatenate(all_labels) if all_labels else np.array([])
    return logits, labels


def build_prediction_frame(df_meta: pd.DataFrame, logits, labels, threshold: float, config_name: str):
    df = df_meta.copy().reset_index(drop=True)
    df = df.iloc[: len(logits)].copy()
    probs = 1 / (1 + np.exp(-np.asarray(logits)))
    preds = (probs >= threshold).astype(int)
    df["Config"] = config_name
    df["Risk_Logit"] = logits
    df["Risk_Score"] = probs
    df["Pred_Label"] = preds
    df["Pred"] = preds
    if "Return_Label" not in df.columns and "Label" in df.columns:
        df["Return_Label"] = df["Label"]
    df["Risk_Label"] = np.asarray(labels).astype(int)
    df["Risk_Group"] = assign_risk_groups(df["Risk_Score"])
    priority = [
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
        "Return_Label",
        "Next_Return",
    ]
    ordered = [c for c in priority if c in df.columns]
    remaining = [c for c in df.columns if c not in ordered]
    return df[ordered + remaining]


def save_appendix_return_outputs(df_pred: pd.DataFrame, result_dir: Path):
    appendix_rows = []
    for key, grp in df_pred.groupby("Pred_Label"):
        appendix_rows.append(
            {
                "Pred_Label": int(key),
                "Count": int(len(grp)),
                "Mean_Next_Return": float(grp["Next_Return"].mean()) if "Next_Return" in grp.columns else 0.0,
                "Mean_Future_5D_Return": float(grp["Future_5D_Return"].mean()),
                "Mean_Future_5D_Volatility": float(grp["Future_5D_Volatility"].mean()),
                "Mean_Future_5D_MDD": float(grp["Future_5D_MDD"].mean()),
            }
        )
    pd.DataFrame(appendix_rows).to_csv(result_dir / "appendix_return_summary.csv", index=False)


def main():
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    args.result_dir.mkdir(parents=True, exist_ok=True)

    checkpoint_path = args.checkpoint_path or (args.output_root / "checkpoints" / "best_model.pth")
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"Model checkpoint not found: {checkpoint_path}")

    test_dataset = StockSequenceDataset(
        str(args.data_path),
        "test",
        normalize=False,
        add_noise=False,
        freq_components=5,
        label_col=args.label_col,
    )
    test_loader = DataLoader(test_dataset, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)
    df_test = test_dataset.flattened_metadata()

    model, decision_threshold = create_model(checkpoint_path, device, num_stocks=test_dataset.num_stocks, disable_graph=args.disable_graph)
    logits, labels = evaluate_model(model, test_loader, device)
    df_pred = build_prediction_frame(df_test, logits, labels, decision_threshold, PRIMARY_CONFIG_NAME)

    preds = df_pred["Pred_Label"].to_numpy(dtype=int)
    labels_np = df_pred["Risk_Label"].to_numpy(dtype=int)
    logits_np = df_pred["Risk_Logit"].to_numpy(dtype=float)

    acc = accuracy_score(labels_np, preds)
    precision, recall, f1 = precision_recall_f1(labels_np, preds)
    auc = roc_auc_score_manual(labels_np, logits_np)
    appendix_sharpe, appendix_mdd, appendix_calmar = compute_appendix_return_metrics(df_pred["Future_5D_Return"])

    summary_df = pd.DataFrame(
        [
            {
                "Config": PRIMARY_CONFIG_NAME,
                "Label_Col": args.label_col,
                "Checkpoint_Path": str(checkpoint_path),
                "Acc": acc,
                "Precision": precision,
                "Recall": recall,
                "F1": f1,
                "AUC": auc,
                "Decision_Threshold": float(decision_threshold),
                "Positive_Rate": float(df_pred["Risk_Label"].mean()) if len(df_pred) else 0.0,
                "Predicted_Positive_Rate": float(df_pred["Pred_Label"].mean()) if len(df_pred) else 0.0,
                "Appendix_Mean_Future_5D_Return": float(df_pred["Future_5D_Return"].mean()) if len(df_pred) else 0.0,
                "Appendix_Sharpe_Future_5D_Return": appendix_sharpe,
                "Appendix_MDD_Future_5D_Return": appendix_mdd,
                "Appendix_Calmar_Future_5D_Return": appendix_calmar,
            }
        ]
    )

    risk_group_stats = build_group_stats(df_pred)
    topk_risk_hits = build_topk_hits(df_pred)
    per_stock_metrics = build_per_stock_metrics(df_pred)

    summary_df.to_csv(args.result_dir / "evaluation_summary.csv", index=False)
    df_pred.to_csv(args.result_dir / "predictions_with_meta.csv", index=False)
    risk_group_stats.to_csv(args.result_dir / "risk_group_stats.csv", index=False)
    topk_risk_hits.to_csv(args.result_dir / "topk_risk_hits.csv", index=False)
    per_stock_metrics.to_csv(args.result_dir / "per_stock_risk_metrics.csv", index=False)
    save_appendix_return_outputs(df_pred, args.result_dir)

    plot_confusion_matrix(labels_np, preds, args.result_dir / "confusion_matrix.png")
    plot_roc_curve(labels_np, logits_np, auc, args.result_dir / "roc_curve.png")
    plot_pr_curve(labels_np, df_pred["Risk_Score"].to_numpy(dtype=float), args.result_dir / "pr_curve.png")
    plot_risk_group_barplot(risk_group_stats, args.result_dir / "risk_group_barplot.png")

    print(summary_df.to_string(index=False))
    print(f"Saved risk evaluation outputs to {args.result_dir}")


if __name__ == "__main__":
    main()
