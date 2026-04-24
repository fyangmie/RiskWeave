import argparse
import json
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.cuda.amp import GradScaler, autocast
from torch.optim.lr_scheduler import CosineAnnealingWarmRestarts, ReduceLROnPlateau
from torch.utils.data import DataLoader
from tqdm import tqdm

from dataset import StockSequenceDataset
from model import AdvancedMultiStockAttention

warnings.filterwarnings("ignore")


def parse_args():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Train the grouped risk-state model on locally generated 60-dim windows.")
    parser.add_argument("--data-path", type=Path, default=script_dir / "processed_stock_sequences.csv")
    parser.add_argument("--output-root", type=Path, default=script_dir / "test_outputs")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--warmup-epochs", type=int, default=10)
    parser.add_argument("--patience", type=int, default=15)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--learning-rate", type=float, default=5e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-5)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=4)
    parser.add_argument("--label-col", type=str, default="Risk_Label")
    parser.add_argument("--label-smoothing", type=float, default=0.0)
    parser.add_argument("--contrastive-weight", type=float, default=0.0)
    parser.add_argument("--bce-weight", type=float, default=1.0)
    parser.add_argument("--focal-weight", type=float, default=0.0)
    parser.add_argument("--pos-weight", type=float, default=None)
    parser.add_argument("--disable-graph", action="store_true")
    parser.add_argument("--disable-mixed-precision", action="store_true")
    return parser.parse_args()


def precision_recall_f1(y_true, y_pred):
    tp = np.sum((y_true == 1) & (y_pred == 1))
    fp = np.sum((y_true == 0) & (y_pred == 1))
    fn = np.sum((y_true == 1) & (y_pred == 0))
    precision = tp / (tp + fp) if tp + fp > 0 else 0.0
    recall = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
    return precision, recall, f1


def roc_auc_score_manual(y_true, logits):
    y_true = np.asarray(y_true).astype(int)
    logits = np.asarray(logits)
    order = np.argsort(logits)[::-1]
    sorted_labels = y_true[order]
    pos = np.sum(sorted_labels)
    neg = len(sorted_labels) - pos
    if pos == 0 or neg == 0:
        return 0.5
    tp = fp = 0
    tprs, fprs = [0.0], [0.0]
    for label in sorted_labels:
        if label == 1:
            tp += 1
        else:
            fp += 1
        tprs.append(tp / pos)
        fprs.append(fp / neg)
    auc = 0.0
    for i in range(1, len(tprs)):
        auc += (fprs[i] - fprs[i - 1]) * (tprs[i] + tprs[i - 1]) / 2
    return float(auc)


def select_best_threshold(logits, labels):
    probs = 1 / (1 + np.exp(-np.asarray(logits)))
    labels = np.asarray(labels).astype(int)
    best = None
    for thr in np.linspace(0.35, 0.65, 61):
        preds = (probs > thr).astype(int)
        acc = float((preds == labels).mean())
        precision, recall, f1 = precision_recall_f1(labels, preds)
        candidate = (acc, f1, precision, recall, thr)
        if best is None or candidate > best:
            best = candidate
    acc, f1, precision, recall, thr = best
    return {"threshold": float(thr), "acc": float(acc), "precision": float(precision), "recall": float(recall), "f1": float(f1)}


def compute_auto_pos_weight(dataset):
    positive_ratio = dataset.positive_ratio()
    if positive_ratio <= 0.0:
        return 1.0, positive_ratio
    if positive_ratio >= 1.0:
        return 1.0, positive_ratio
    neg_ratio = 1.0 - positive_ratio
    return float(neg_ratio / positive_ratio), positive_ratio


class AdvancedFocalLoss(nn.Module):
    def __init__(self, alpha=0.25, gamma=2.0, reduction="mean", label_smoothing=0.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.reduction = reduction
        self.label_smoothing = label_smoothing

    def forward(self, logits, targets):
        targets_smooth = targets * (1 - self.label_smoothing) + self.label_smoothing / 2
        p = torch.sigmoid(logits)
        ce_loss = F.binary_cross_entropy_with_logits(logits, targets_smooth, reduction="none")
        p_t = p * targets_smooth + (1 - p) * (1 - targets_smooth)
        loss = ce_loss * ((1 - p_t) ** self.gamma)
        alpha_t = self.alpha * targets_smooth + (1 - self.alpha) * (1 - targets_smooth)
        focal_loss = alpha_t * loss
        if self.reduction == "mean":
            return focal_loss.mean()
        if self.reduction == "sum":
            return focal_loss.sum()
        return focal_loss


class BCEWithLogitsLossSmoothed(nn.Module):
    def __init__(self, label_smoothing=0.0, pos_weight=None):
        super().__init__()
        self.label_smoothing = label_smoothing
        self.pos_weight = pos_weight

    def forward(self, logits, targets):
        if self.label_smoothing > 0:
            targets = targets * (1 - self.label_smoothing) + self.label_smoothing / 2
        return F.binary_cross_entropy_with_logits(logits, targets, pos_weight=self.pos_weight)


class CentralizedAdamW(torch.optim.AdamW):
    def __init__(self, params, lr=1e-3, weight_decay=1e-5):
        super().__init__(params, lr=lr, weight_decay=weight_decay)

    def step(self, closure=None):
        for group in self.param_groups:
            for p in group["params"]:
                if p.grad is None:
                    continue
                grad = p.grad.data
                if grad.is_sparse:
                    raise RuntimeError("Gradient Centralization does not support sparse gradients")
                if grad.dim() > 1:
                    grad_mean = grad.mean(dim=list(range(1, grad.dim())), keepdim=True)
                    p.grad.data = grad - grad_mean
        super().step(closure)


def plot_training_curves(train_losses, val_losses, train_accs, val_accs, lr_history, save_path):
    fig, axs = plt.subplots(3, 1, figsize=(12, 18))
    epochs = list(range(1, len(train_losses) + 1))

    axs[0].plot(epochs, train_losses, label="Train Loss", color="blue", marker="o")
    axs[0].plot(epochs, val_losses, label="Val Loss", color="red", marker="x")
    axs[0].set_title("Training and Validation Loss")
    axs[0].legend()
    axs[0].grid(True)

    axs[1].plot(epochs, train_accs, label="Train Acc", color="green", marker="o")
    axs[1].plot(epochs, val_accs, label="Val Acc", color="orange", marker="x")
    axs[1].set_title("Training and Validation Accuracy")
    axs[1].legend()
    axs[1].grid(True)

    axs[2].plot(epochs, lr_history, label="Learning Rate", color="purple", marker=".")
    axs[2].set_title("Learning Rate Schedule")
    axs[2].set_yscale("log")
    axs[2].legend()
    axs[2].grid(True)

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.close()


def main():
    args = parse_args()
    if args.bce_weight < 0 or args.focal_weight < 0:
        raise ValueError("bce-weight and focal-weight must be non-negative.")
    if args.bce_weight == 0 and args.focal_weight == 0:
        raise ValueError("At least one of bce-weight or focal-weight must be positive.")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    mixed_precision = torch.cuda.is_available() and not args.disable_mixed_precision
    print(f"Training on device: {device}")

    torch.manual_seed(42)
    np.random.seed(42)

    args.output_root.mkdir(parents=True, exist_ok=True)
    checkpoint_dir = args.output_root / "checkpoints"
    log_dir = args.output_root / "logs"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    best_model_path = checkpoint_dir / "best_model.pth"
    last_good_model_path = checkpoint_dir / "last_good_model.pth"
    curves_path = log_dir / "training_curves.png"
    log_path = log_dir / "train_log_detailed.csv"
    config_path = args.output_root / "config.json"
    summary_path = args.output_root / "training_summary.json"

    print("Loading and processing dataset...")
    train_dataset = StockSequenceDataset(csv_path=str(args.data_path), split="train", normalize=True, add_noise=True, freq_components=5, label_col=args.label_col)
    val_dataset = StockSequenceDataset(csv_path=str(args.data_path), split="val", normalize=True, add_noise=False, freq_components=5, label_col=args.label_col)

    loader_kwargs = {"batch_size": args.batch_size, "num_workers": args.num_workers, "pin_memory": torch.cuda.is_available()}
    train_loader = DataLoader(train_dataset, shuffle=True, persistent_workers=args.num_workers > 0, **loader_kwargs)
    val_loader = DataLoader(val_dataset, shuffle=False, persistent_workers=args.num_workers > 0, **loader_kwargs)

    if args.pos_weight is None:
        pos_weight_value, train_positive_ratio = compute_auto_pos_weight(train_dataset)
    else:
        pos_weight_value = float(args.pos_weight)
        train_positive_ratio = train_dataset.positive_ratio()
    pos_weight_tensor = torch.tensor(pos_weight_value, dtype=torch.float32, device=device)

    print(f"Dataset loaded: Train samples: {len(train_dataset)}, Val samples: {len(val_dataset)}")
    print(f"Training label column: {args.label_col}")
    print(f"Train positive ratio: {train_positive_ratio:.4f}")
    print(f"Auto pos_weight: {pos_weight_value:.4f}")

    model = AdvancedMultiStockAttention(
        seq_len=30,
        num_stocks=train_dataset.num_stocks,
        feature_dim=60,
        embed_dim=256,
        num_heads=8,
        num_layers=3,
        dropout=0.2,
        sparsity=0.05,
        fft_components=5,
        graph_hidden_dim=128,
        use_contrastive=True,
        contrastive_margin=1.0,
        use_graph=not args.disable_graph,
    ).to(device)

    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Model initialized with {total_params:,} trainable parameters")

    optimizer = CentralizedAdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    scheduler_cosine = CosineAnnealingWarmRestarts(optimizer, T_0=10, T_mult=2, eta_min=1e-6)
    scheduler_plateau = ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=5)
    scaler = GradScaler(enabled=mixed_precision)

    bce_loss = BCEWithLogitsLossSmoothed(label_smoothing=args.label_smoothing, pos_weight=pos_weight_tensor)
    focal_loss = AdvancedFocalLoss(alpha=0.3, gamma=2.5, label_smoothing=args.label_smoothing)

    config = vars(args).copy()
    config['label_col'] = args.label_col
    config['auto_pos_weight'] = pos_weight_value
    config['train_positive_ratio'] = train_positive_ratio
    config_path.write_text(json.dumps(config, indent=2, default=str))

    train_losses, val_losses, train_accs, val_accs, lr_history = [], [], [], [], []
    val_aucs, val_f1s, val_thresholds, val_precisions, val_recalls = [], [], [], [], []
    best_val_score = float("-inf")
    best_val_acc = 0.0
    best_decision_threshold = 0.5
    best_val_auc = 0.5
    best_val_f1 = 0.0
    counter = 0

    for epoch in range(args.epochs):
        if epoch < args.warmup_epochs:
            for param_group in optimizer.param_groups:
                param_group["lr"] = args.learning_rate * (epoch + 1) / args.warmup_epochs
        lr_history.append(optimizer.param_groups[0]["lr"])

        model.train()
        total_train_loss = 0.0
        train_correct = 0
        train_total = 0
        total_contrast_loss = 0.0
        accum_steps = 0

        train_pbar = tqdm(train_loader, desc=f"Epoch {epoch + 1:03d}/{args.epochs} Train")
        for seq, label, _meta in train_pbar:
            seq, label = seq.to(device), label.to(device)
            with autocast(enabled=mixed_precision):
                logits, contrast_loss = model(seq, labels=label)
                main_loss = args.bce_weight * bce_loss(logits, label) + args.focal_weight * focal_loss(logits, label)
                if contrast_loss is not None and args.contrastive_weight > 0:
                    main_loss += args.contrastive_weight * contrast_loss
                    total_contrast_loss += contrast_loss.item()

            if mixed_precision:
                scaler.scale(main_loss / args.gradient_accumulation_steps).backward()
            else:
                (main_loss / args.gradient_accumulation_steps).backward()

            accum_steps += 1
            if accum_steps % args.gradient_accumulation_steps == 0:
                if mixed_precision:
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    optimizer.step()
                optimizer.zero_grad()
                accum_steps = 0

            if torch.isnan(main_loss) or torch.isinf(main_loss):
                print(f"NaN/Inf detected at epoch {epoch + 1}, restoring last checkpoint if present.")
                optimizer.zero_grad()
                for param_group in optimizer.param_groups:
                    param_group["lr"] *= 0.8
                if last_good_model_path.exists():
                    payload = torch.load(last_good_model_path, map_location=device)
                    model.load_state_dict(payload['state_dict'] if isinstance(payload, dict) and 'state_dict' in payload else payload)
                continue

            total_train_loss += main_loss.item()
            pred = (torch.sigmoid(logits) > 0.5).float()
            train_correct += (pred == label).sum().item()
            train_total += label.numel()
            train_pbar.set_postfix(main_loss=f"{main_loss.item():.4f}", contrast=f"{contrast_loss.item() if contrast_loss is not None else 0:.4f}")

        train_acc = train_correct / train_total if train_total > 0 else 0.0
        avg_train_loss = total_train_loss / max(len(train_loader), 1)
        train_losses.append(avg_train_loss)
        train_accs.append(train_acc)

        model.eval()
        total_val_loss = 0.0
        val_contrast_loss = 0.0
        val_pbar = tqdm(val_loader, desc=f"Epoch {epoch + 1:03d} Validation")
        val_logits_all, val_labels_all = [], []
        with torch.no_grad():
            for seq, label, _meta in val_pbar:
                seq, label = seq.to(device), label.to(device)
                with autocast(enabled=mixed_precision):
                    logits, contrast_loss = model(seq, labels=label)
                    val_loss = bce_loss(logits, label)
                total_val_loss += val_loss.item()
                if contrast_loss is not None:
                    val_contrast_loss += contrast_loss.item()
                val_logits_all.append(logits.detach().cpu().numpy().reshape(-1))
                val_labels_all.append(label.detach().cpu().numpy().reshape(-1))
                val_pbar.set_postfix(val_loss=f"{val_loss.item():.4f}")

        val_labels_np = np.concatenate(val_labels_all) if val_labels_all else np.array([])
        val_logits_np = np.concatenate(val_logits_all) if val_logits_all else np.array([])
        threshold_info = select_best_threshold(val_logits_np, val_labels_np) if len(val_labels_np) else {"threshold": 0.5, "acc": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0}
        val_acc = threshold_info["acc"]
        val_f1 = threshold_info["f1"]
        val_auc = roc_auc_score_manual(val_labels_np, val_logits_np) if len(val_labels_np) else 0.5
        avg_val_loss = total_val_loss / max(len(val_loader), 1)
        val_losses.append(avg_val_loss)
        val_accs.append(val_acc)
        val_aucs.append(val_auc)
        val_f1s.append(val_f1)
        val_thresholds.append(threshold_info["threshold"])
        val_precisions.append(threshold_info["precision"])
        val_recalls.append(threshold_info["recall"])

        scheduler_cosine.step()
        scheduler_plateau.step(val_auc)

        if (epoch + 1) % 5 == 0:
            torch.save(model.state_dict(), checkpoint_dir / f"epoch_{epoch + 1}_checkpoint.pth")

        current_score = val_auc + 0.05 * val_f1
        if current_score > best_val_score:
            best_val_score = current_score
            best_val_acc = val_acc
            best_val_auc = val_auc
            best_val_f1 = val_f1
            best_decision_threshold = threshold_info["threshold"]
            checkpoint_payload = {
                "state_dict": model.state_dict(),
                "decision_threshold": best_decision_threshold,
                "best_val_acc": best_val_acc,
                "best_val_auc": best_val_auc,
                "best_val_f1": best_val_f1,
                "epoch": epoch + 1,
                "label_col": args.label_col,
                "pos_weight": pos_weight_value,
            }
            torch.save(checkpoint_payload, best_model_path)
            torch.save(checkpoint_payload, last_good_model_path)
            counter = 0
        else:
            counter += 1
            if counter >= args.patience:
                print(f"Early stopping at epoch {epoch + 1}")
                break

        print(
            f"Epoch {epoch + 1}: train_loss={avg_train_loss:.4f} train_acc={train_acc:.4f} "
            f"val_loss={avg_val_loss:.4f} val_acc={val_acc:.4f} val_auc={val_auc:.4f} val_f1={val_f1:.4f} "
            f"precision={threshold_info['precision']:.4f} recall={threshold_info['recall']:.4f} "
            f"thr={threshold_info['threshold']:.2f} contrast_train={total_contrast_loss:.4f} contrast_val={val_contrast_loss:.4f}"
        )

    plot_training_curves(train_losses, val_losses, train_accs, val_accs, lr_history, curves_path)
    pd.DataFrame(
        {
            "epoch": range(1, len(train_losses) + 1),
            "train_loss": train_losses,
            "val_loss": val_losses,
            "train_acc": train_accs,
            "val_acc": val_accs,
            "val_auc": val_aucs,
            "val_f1": val_f1s,
            "val_precision": val_precisions,
            "val_recall": val_recalls,
            "decision_threshold": val_thresholds,
            "lr": lr_history[: len(train_losses)],
        }
    ).to_csv(log_path, index=False)

    summary = {
        "label_col": args.label_col,
        "train_positive_ratio": train_positive_ratio,
        "pos_weight": pos_weight_value,
        "epochs_ran": len(train_losses),
        "best_val_acc": best_val_acc,
        "best_val_auc": best_val_auc,
        "best_val_f1": best_val_f1,
        "best_decision_threshold": best_decision_threshold,
        "best_model_path": str(best_model_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2))

    print(f"Training completed after {len(train_losses)} epochs")
    print(f"Best validation accuracy: {best_val_acc:.4f}")
    print(f"Best decision threshold: {best_decision_threshold:.2f}")
    print(f"Best model saved to {best_model_path}")


if __name__ == "__main__":
    main()
