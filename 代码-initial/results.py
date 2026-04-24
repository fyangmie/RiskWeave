import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


PRIMARY_METRICS = ["Acc", "Precision", "Recall", "F1", "AUC"]


def parse_args():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Summarize risk evaluation outputs into formal tables and plots.")
    parser.add_argument("--result-dir", type=Path, default=script_dir / "test_outputs" / "evaluation_results")
    return parser.parse_args()


def build_paper_table(summary: pd.DataFrame):
    cols = [c for c in ["Config", "Label_Col", *PRIMARY_METRICS, "Decision_Threshold", "Positive_Rate", "Predicted_Positive_Rate"] if c in summary.columns]
    return summary[cols].copy()


def plot_primary_metrics(summary: pd.DataFrame, save_path: Path):
    metric_df = summary[[c for c in PRIMARY_METRICS if c in summary.columns]].melt(var_name="Metric", value_name="Score")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    sns.barplot(data=metric_df, x="Metric", y="Score", palette="Blues_d", ax=ax)
    ax.set_ylim(0, 1)
    ax.set_title("Primary Risk-State Metrics")
    ax.set_ylabel("Score")
    ax.set_xlabel("")
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_per_stock_metrics(per_stock: pd.DataFrame, save_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    sns.barplot(data=per_stock, x="Stock", y="AUC", palette="crest", ax=axes[0])
    axes[0].set_ylim(0, 1)
    axes[0].set_title("Per-Stock AUC")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("AUC")

    sns.barplot(data=per_stock, x="Stock", y="F1", palette="flare", ax=axes[1])
    axes[1].set_ylim(0, 1)
    axes[1].set_title("Per-Stock F1")
    axes[1].set_xlabel("")
    axes[1].set_ylabel("F1")

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_risk_group_summary(risk_group_stats: pd.DataFrame, save_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    sns.barplot(data=risk_group_stats, x="Risk_Group", y="Risk_Hit_Rate", order=["Low", "Medium", "High"], palette="viridis", ax=axes[0])
    axes[0].set_ylim(0, 1)
    axes[0].set_title("Risk Hit Rate by Group")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("Hit Rate")

    sns.barplot(data=risk_group_stats, x="Risk_Group", y="Mean_Future_5D_Volatility", order=["Low", "Medium", "High"], palette="mako", ax=axes[1])
    axes[1].set_title("Future 5D Volatility by Group")
    axes[1].set_xlabel("")
    axes[1].set_ylabel("Mean Volatility")

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_topk_hits(topk: pd.DataFrame, save_path: Path):
    topk = topk.copy()
    topk["TopK_Label"] = topk["TopK_Fraction"].map(lambda x: f"Top {int(x * 100)}%")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    sns.barplot(data=topk, x="TopK_Label", y="Risk_Hit_Rate", palette="rocket", ax=ax)
    ax.set_ylim(0, 1)
    ax.set_title("Top-K Risk Hit Rate")
    ax.set_xlabel("")
    ax.set_ylabel("Hit Rate")
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    args = parse_args()
    summary_path = args.result_dir / "evaluation_summary.csv"
    per_stock_path = args.result_dir / "per_stock_risk_metrics.csv"
    group_stats_path = args.result_dir / "risk_group_stats.csv"
    topk_path = args.result_dir / "topk_risk_hits.csv"

    for path in [summary_path, per_stock_path, group_stats_path, topk_path]:
        if not path.exists():
            raise FileNotFoundError(f"Required evaluation artifact not found: {path}")

    summary = pd.read_csv(summary_path)
    per_stock = pd.read_csv(per_stock_path)
    risk_group_stats = pd.read_csv(group_stats_path)
    topk = pd.read_csv(topk_path)

    paper_table = build_paper_table(summary)
    paper_table.to_csv(args.result_dir / "paper_metrics_table.csv", index=False)
    paper_table.to_latex(args.result_dir / "paper_metrics_table.tex", index=False, float_format="%.4f")

    plot_primary_metrics(summary, args.result_dir / "primary_risk_metrics.png")
    plot_per_stock_metrics(per_stock, args.result_dir / "per_stock_risk_metrics.png")
    plot_risk_group_summary(risk_group_stats, args.result_dir / "risk_group_summary.png")
    plot_topk_hits(topk, args.result_dir / "topk_risk_hits.png")

    print(paper_table.to_string(index=False))
    print(f"Saved risk summary artifacts to {args.result_dir}")


if __name__ == "__main__":
    main()
