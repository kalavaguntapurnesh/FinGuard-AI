"""Binary SMS-spam metrics, thresholding and group-bootstrap intervals."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


def predictions_from_threshold(scores: Iterable[float], threshold: float) -> np.ndarray:
    return (np.asarray(list(scores), dtype=float) >= threshold).astype(int)


def calculate_metrics(
    y_true: Iterable[int],
    y_pred: Iterable[int],
    scores: Iterable[float] | None = None,
    score_type: str | None = None,
) -> dict[str, Any]:
    truth = np.asarray(list(y_true), dtype=int)
    predictions = np.asarray(list(y_pred), dtype=int)
    tn, fp, fn, tp = confusion_matrix(truth, predictions, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) else 0.0
    fpr = float(fp / (fp + tn)) if (fp + tn) else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) else 0.0
    result: dict[str, Any] = {
        "support": int(len(truth)),
        "ham_support": int((truth == 0).sum()),
        "spam_support": int((truth == 1).sum()),
        "accuracy": float(accuracy_score(truth, predictions)),
        "spam_precision": float(precision_score(truth, predictions, pos_label=1, zero_division=0)),
        "spam_recall": float(recall_score(truth, predictions, pos_label=1, zero_division=0)),
        "spam_f1": float(f1_score(truth, predictions, pos_label=1, zero_division=0)),
        "macro_f1": float(f1_score(truth, predictions, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(truth, predictions, average="weighted", zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(truth, predictions)),
        "specificity": specificity,
        "false_positive_rate": fpr,
        "false_negative_rate": fnr,
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "score_type": score_type or "not_available",
        "roc_auc": None,
        "average_precision": None,
        "brier_score": None,
        "log_loss": None,
    }
    if scores is not None and len(np.unique(truth)) == 2:
        values = np.asarray(list(scores), dtype=float)
        result["roc_auc"] = float(roc_auc_score(truth, values))
        result["average_precision"] = float(average_precision_score(truth, values))
        if score_type == "uncalibrated_probability":
            clipped = np.clip(values, 1e-12, 1.0 - 1e-12)
            result["brier_score"] = float(np.mean((clipped - truth) ** 2))
            result["log_loss"] = float(log_loss(truth, np.column_stack([1 - clipped, clipped]), labels=[0, 1]))
    return result


def choose_validation_threshold(
    y_true: Iterable[int],
    scores: Iterable[float],
    default_threshold: float,
) -> tuple[float, dict[str, Any]]:
    truth = np.asarray(list(y_true), dtype=int)
    values = np.asarray(list(scores), dtype=float)
    precision, recall, thresholds = precision_recall_curve(truth, values, pos_label=1)
    candidates = set(float(value) for value in thresholds)
    candidates.add(float(default_threshold))
    evaluated: list[tuple[tuple[float, ...], float, dict[str, Any]]] = []
    for threshold in candidates:
        predictions = predictions_from_threshold(values, threshold)
        metrics = calculate_metrics(truth, predictions)
        tie_key = (
            -metrics["spam_f1"],
            metrics["false_positive_rate"],
            -metrics["spam_precision"],
            abs(threshold - default_threshold),
            -threshold,
        )
        evaluated.append((tie_key, threshold, metrics))
    _, selected, selected_metrics = min(evaluated, key=lambda item: item[0])
    return selected, selected_metrics


def group_bootstrap_intervals(
    y_true: Iterable[int],
    y_pred: Iterable[int],
    group_ids: Iterable[str],
    replicates: int = 1000,
    seed: int = 42,
) -> dict[str, dict[str, float]]:
    truth = np.asarray(list(y_true), dtype=int)
    predictions = np.asarray(list(y_pred), dtype=int)
    groups = np.asarray(list(group_ids), dtype=str)
    unique_groups = np.unique(groups)
    rng = np.random.default_rng(seed)
    samples: dict[str, list[float]] = {
        "accuracy": [],
        "spam_recall": [],
        "spam_f1": [],
        "specificity": [],
    }
    indexes_by_group = {group: np.flatnonzero(groups == group) for group in unique_groups}
    for _ in range(replicates):
        selected_groups = rng.choice(unique_groups, size=len(unique_groups), replace=True)
        selected_indexes = np.concatenate([indexes_by_group[group] for group in selected_groups])
        metrics = calculate_metrics(truth[selected_indexes], predictions[selected_indexes])
        for name in samples:
            samples[name].append(float(metrics[name]))
    return {
        name: {
            "lower_95": float(np.quantile(values, 0.025)),
            "upper_95": float(np.quantile(values, 0.975)),
        }
        for name, values in samples.items()
    }


def require_binary_label_compatibility(labels: Iterable[int]) -> None:
    values = set(int(value) for value in labels)
    if values != {0, 1}:
        raise ValueError("Classification metrics require compatible positive and negative labels.")
