"""Train and select Phase 3 SMS-spam pipelines without opening the test data."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import mlflow
import numpy as np
import pandas as pd
import psutil
import yaml
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import precision_recall_curve, roc_curve
from threadpoolctl import threadpool_limits

from ml.evaluation.benchmark import (
    measure_batch_latency,
    measure_prediction_latency,
    serialized_size_bytes,
)
from ml.evaluation.calibration import reliability_data
from ml.evaluation.metrics import (
    calculate_metrics,
    choose_validation_threshold,
    predictions_from_threshold,
)
from ml.training.features import build_feature_transformer
from ml.training.model_factory import build_dummy_classifier, build_model_specs
from ml.training.model_selection import build_group_cv, search_model


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs/phase3_ml.yaml"
FEATURE_NAMES = ("word", "char", "combined")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _source_fingerprints() -> dict[str, str]:
    paths = (
        CONFIG_PATH,
        ROOT / "requirements-ml.txt",
        ROOT / "ml/training/features.py",
        ROOT / "ml/training/model_factory.py",
        ROOT / "ml/training/model_selection.py",
        ROOT / "ml/training/train.py",
        ROOT / "ml/evaluation/metrics.py",
        ROOT / "ml/evaluation/calibration.py",
        ROOT / "ml/evaluation/benchmark.py",
        ROOT / "scripts/train_phase3.py",
    )
    return {
        str(path.relative_to(ROOT)): sha256_file(path)
        for path in paths
    }


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def load_development_frames(config: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = []
    for name in ("train", "validation"):
        dataset = config["datasets"][name]
        path = ROOT / dataset["path"]
        actual = sha256_file(path)
        if actual != dataset["sha256"]:
            raise ValueError(f"{name} dataset checksum mismatch: {actual}")
        frame = pd.read_csv(path, dtype={"redacted_text": "string"})
        if len(frame) != int(dataset["rows"]):
            raise ValueError(f"{name} dataset row count mismatch.")
        required = {"record_id", "redacted_text", "label", "duplicate_group_id"}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{name} dataset is missing required columns: {sorted(missing)}")
        if frame["redacted_text"].isna().any() or frame["redacted_text"].str.strip().eq("").any():
            raise ValueError(f"{name} dataset contains missing or empty message text.")
        if frame["record_id"].isna().any() or frame["record_id"].duplicated().any():
            raise ValueError(f"{name} dataset contains missing or duplicate record IDs.")
        if frame["duplicate_group_id"].isna().any():
            raise ValueError(f"{name} dataset contains a missing duplicate-group ID.")
        if set(frame["label"].astype(int)) != {0, 1}:
            raise ValueError(f"{name} dataset does not contain both expected labels.")
        frames.append(frame)
    return frames[0], frames[1]


def _get_scores(model: Any, texts: list[str]) -> tuple[np.ndarray, str, float]:
    classifier = model.named_steps["classifier"]
    if hasattr(classifier, "predict_proba"):
        scores = model.predict_proba(texts)[:, 1]
        return np.asarray(scores), "uncalibrated_probability", 0.5
    if hasattr(classifier, "decision_function"):
        scores = model.decision_function(texts)
        return np.asarray(scores), "decision_score", 0.0
    raise TypeError("The selected estimator exposes neither probabilities nor decision scores.")


def _json_params(parameters: dict[str, Any]) -> str:
    return json.dumps(parameters, sort_keys=True, default=str)


def _class_counts(labels: np.ndarray) -> dict[str, int]:
    return {
        "ham": int(np.count_nonzero(labels == 0)),
        "spam": int(np.count_nonzero(labels == 1)),
    }


def _mlflow_uri(config: dict[str, Any]) -> str:
    tracking_path = ROOT / config["experiment"]["tracking_uri"]
    tracking_path.mkdir(parents=True, exist_ok=True)
    return tracking_path.resolve().as_uri()


def _log_search_candidates(
    experiment: mlflow.entities.Experiment,
    config_id: str,
    model_name: str,
    feature_name: str,
    cv_results: dict[str, Any],
    best_index: int,
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, parameters in enumerate(cv_results["params"]):
        row = {
            "configuration_id": config_id,
            "model": model_name,
            "feature": feature_name,
            "candidate_index": index,
            "parameters": _json_params(parameters),
            "mean_cv_spam_f1": float(cv_results["mean_test_spam_f1"][index]),
            "std_cv_spam_f1": float(cv_results["std_test_spam_f1"][index]),
            "mean_cv_macro_f1": float(cv_results["mean_test_macro_f1"][index]),
            "mean_fit_seconds": float(cv_results["mean_fit_time"][index]),
            "rank_cv_spam_f1": int(cv_results["rank_test_spam_f1"][index]),
            "selected_within_configuration": index == best_index,
        }
        rows.append(row)
        with mlflow.start_run(
            experiment_id=experiment.experiment_id,
            run_name=f"{config_id}-candidate-{index + 1:02d}",
        ):
            mlflow.set_tags({
                "configuration_id": config_id,
                "model": model_name,
                "feature": feature_name,
                "dataset_version": config["experiment"]["dataset_version"],
                "stage": "training_group_cv",
                "selected_within_configuration": str(index == best_index).lower(),
            })
            mlflow.log_params({
                "seed": config["experiment"]["seed"],
                "parameters_json": row["parameters"],
                "cv_splits": config["validation"]["cv_splits"],
            })
            mlflow.log_metrics({
                "mean_cv_spam_f1": row["mean_cv_spam_f1"],
                "std_cv_spam_f1": row["std_cv_spam_f1"],
                "mean_cv_macro_f1": row["mean_cv_macro_f1"],
                "mean_fit_seconds": row["mean_fit_seconds"],
                "rank_cv_spam_f1": row["rank_cv_spam_f1"],
            })
    return rows


def _feature_weight_summary(model: Any, top_n: int = 20) -> pd.DataFrame:
    classifier = model.named_steps["classifier"]
    if hasattr(classifier, "coef_"):
        weights = np.asarray(classifier.coef_[0], dtype=float)
    elif hasattr(classifier, "feature_log_prob_") and classifier.feature_log_prob_.shape[0] == 2:
        weights = np.asarray(classifier.feature_log_prob_[1] - classifier.feature_log_prob_[0])
    else:
        return pd.DataFrame(columns=["rank", "direction", "absolute_weight"])
    indexes = np.argsort(np.abs(weights))[::-1][:top_n]
    return pd.DataFrame([
        {
            "rank": rank,
            "direction": "spam" if weights[index] >= 0 else "ham",
            "absolute_weight": float(abs(weights[index])),
        }
        for rank, index in enumerate(indexes, start=1)
    ])


def _write_validation_figures(
    results: pd.DataFrame,
    selected: dict[str, Any],
    threshold_rows: pd.DataFrame,
    validation_scores: np.ndarray,
    validation_labels: np.ndarray,
    score_type: str,
    reliability: dict[str, Any] | None,
    figures_dir: Path,
) -> None:
    import matplotlib.pyplot as plt
    import seaborn as sns
    from sklearn.metrics import confusion_matrix

    sns.set_theme(style="whitegrid")
    figures_dir.mkdir(parents=True, exist_ok=True)
    primary = results.loc[results["configuration_id"] != "D00"].copy()

    plt.figure(figsize=(10, 5))
    sns.barplot(data=primary, x="configuration_id", y="validation_spam_f1", hue="feature")
    plt.ylabel("Validation spam F1")
    plt.title("Validation comparison across nine primary configurations")
    plt.tight_layout()
    plt.savefig(figures_dir / "phase3_validation_model_comparison.png", dpi=180)
    plt.savefig(figures_dir / "phase3_validation_model_comparison.pdf")
    plt.close()

    melted = primary.melt(
        id_vars="configuration_id",
        value_vars=["validation_spam_precision", "validation_spam_recall", "validation_spam_f1"],
        var_name="metric",
        value_name="score",
    )
    plt.figure(figsize=(12, 5))
    sns.barplot(data=melted, x="configuration_id", y="score", hue="metric")
    plt.ylim(0, 1)
    plt.title("Validation spam precision, recall and F1")
    plt.tight_layout()
    plt.savefig(figures_dir / "phase3_precision_recall_f1.png", dpi=180)
    plt.savefig(figures_dir / "phase3_precision_recall_f1.pdf")
    plt.close()

    feature_summary = primary.groupby("feature", as_index=False)[
        "validation_spam_f1"
    ].mean()
    plt.figure(figsize=(7, 4))
    sns.barplot(data=feature_summary, x="feature", y="validation_spam_f1")
    plt.ylim(0, 1)
    plt.title("Mean validation spam F1 by TF-IDF representation")
    plt.tight_layout()
    plt.savefig(figures_dir / "phase3_feature_comparison.png", dpi=180)
    plt.savefig(figures_dir / "phase3_feature_comparison.pdf")
    plt.close()

    labels = validation_labels
    preds = predictions_from_threshold(validation_scores, selected["threshold"])
    matrix = confusion_matrix(labels, preds, labels=[0, 1])
    plt.figure(figsize=(5, 4))
    sns.heatmap(matrix, annot=True, fmt="d", cmap="Blues", xticklabels=["ham", "spam"], yticklabels=["ham", "spam"])
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.title("Selected model validation confusion matrix")
    plt.tight_layout()
    plt.savefig(figures_dir / "phase3_validation_confusion_matrix.png", dpi=180)
    plt.savefig(figures_dir / "phase3_validation_confusion_matrix.pdf")
    plt.close()

    plt.figure(figsize=(7, 5))
    for _, row in primary.iterrows():
        curve_path = figures_dir / f".{row['configuration_id']}_curve.json"
        if curve_path.exists():
            curve = json.loads(curve_path.read_text(encoding="utf-8"))
            plt.plot(curve["fpr"], curve["tpr"], label=row["configuration_id"])
    plt.plot([0, 1], [0, 1], linestyle="--", color="gray")
    plt.xlabel("False positive rate")
    plt.ylabel("True positive rate")
    plt.title("Validation ROC curves")
    plt.legend(fontsize=7, ncol=2)
    plt.tight_layout()
    plt.savefig(figures_dir / "phase3_validation_roc_curves.png", dpi=180)
    plt.savefig(figures_dir / "phase3_validation_roc_curves.pdf")
    plt.close()

    plt.figure(figsize=(7, 5))
    for _, row in primary.iterrows():
        curve_path = figures_dir / f".{row['configuration_id']}_curve.json"
        if curve_path.exists():
            curve = json.loads(curve_path.read_text(encoding="utf-8"))
            plt.plot(curve["recall"], curve["precision"], label=row["configuration_id"])
    plt.xlabel("Spam recall")
    plt.ylabel("Spam precision")
    plt.title("Validation precision-recall curves")
    plt.legend(fontsize=7, ncol=2)
    plt.tight_layout()
    plt.savefig(figures_dir / "phase3_validation_pr_curves.png", dpi=180)
    plt.savefig(figures_dir / "phase3_validation_pr_curves.pdf")
    plt.close()

    if not threshold_rows.empty:
        plt.figure(figsize=(7, 5))
        plt.plot(threshold_rows["threshold"], threshold_rows["spam_f1"], label="Spam F1")
        plt.plot(threshold_rows["threshold"], threshold_rows["spam_recall"], label="Spam recall")
        plt.plot(threshold_rows["threshold"], threshold_rows["false_positive_rate"], label="False-positive rate")
        plt.axvline(selected["threshold"], linestyle="--", color="black", label="Selected threshold")
        plt.xlabel("Raw score threshold")
        plt.ylabel("Validation metric")
        plt.title("Validation-only threshold trade-off")
        plt.legend()
        plt.tight_layout()
        plt.savefig(figures_dir / "phase3_threshold_tradeoff.png", dpi=180)
        plt.savefig(figures_dir / "phase3_threshold_tradeoff.pdf")
        plt.close()

    if reliability and score_type == "uncalibrated_probability":
        plt.figure(figsize=(6, 5))
        plt.plot(
            reliability["mean_predicted_probability"],
            reliability["observed_fraction_positive"],
            marker="o",
            label="Selected model (uncalibrated)",
        )
        plt.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Ideal")
        plt.xlabel("Mean predicted probability")
        plt.ylabel("Observed spam fraction")
        plt.title("Validation reliability diagnostic")
        plt.legend()
        plt.tight_layout()
        plt.savefig(figures_dir / "phase3_calibration_reliability.png", dpi=180)
        plt.savefig(figures_dir / "phase3_calibration_reliability.pdf")
        plt.close()

    for metric, filename, title in (
        ("training_seconds", "phase3_training_duration", "Training duration by configuration"),
        ("model_size_bytes", "phase3_model_size", "Serialized model size by configuration"),
        ("validation_inference_p95_ms", "phase3_inference_latency", "Validation-sample inference latency"),
        ("validation_batch_p95_ms", "phase3_batch_inference_latency", "Full validation-batch inference latency"),
    ):
        plt.figure(figsize=(10, 5))
        sns.barplot(data=primary, x="configuration_id", y=metric, hue="feature")
        plt.title(title)
        plt.ylabel(metric.replace("_", " "))
        plt.tight_layout()
        plt.savefig(figures_dir / f"{filename}.png", dpi=180)
        plt.savefig(figures_dir / f"{filename}.pdf")
        plt.close()


def run_training(config_path: Path = CONFIG_PATH) -> dict[str, Any]:
    config = load_config(config_path)
    train, validation = load_development_frames(config)
    if set(train["record_id"]) & set(validation["record_id"]):
        raise ValueError("A record ID appears in both training and validation.")
    data_cfg = config["data"]
    train_texts = train[data_cfg["text_column"]].astype(str).tolist()
    validation_texts = validation[data_cfg["text_column"]].astype(str).tolist()
    y_train = train[data_cfg["label_column"]].astype(int).to_numpy()
    y_validation = validation[data_cfg["label_column"]].astype(int).to_numpy()
    train_groups = train[data_cfg["group_column"]].astype(str).to_numpy()
    validation_groups = validation[data_cfg["group_column"]].astype(str).to_numpy()
    if set(train_groups) & set(validation_groups):
        raise ValueError("A duplicate-connected group appears in both training and validation.")

    seed = int(config["experiment"]["seed"])
    cv_splits = build_group_cv(
        y_train,
        train_groups,
        seed,
        int(config["validation"]["cv_splits"]),
    )
    models = build_model_specs(config)
    feature_metrics: dict[str, dict[str, float]] = {}
    for feature_name in FEATURE_NAMES:
        transformer = build_feature_transformer(feature_name, config["features"])
        feature_metrics[feature_name] = _measure_features(
            transformer,
            train_texts,
            validation_texts,
        )

    mlflow.set_tracking_uri(_mlflow_uri(config))
    experiment = mlflow.set_experiment(config["experiment"]["development_experiment"])
    output_dir = ROOT / config["experiment"]["output_dir"]
    tables_dir = ROOT / config["experiment"]["metrics_dir"]
    figures_dir = ROOT / config["experiment"]["figures_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    candidates: list[dict[str, Any]] = []
    cv_rows: list[dict[str, Any]] = []
    counter = 1
    process = psutil.Process(os.getpid())
    rss_before = process.memory_info().rss
    cpu_before = time.process_time()
    with threadpool_limits(limits=1):
        for model_spec in models:
            for feature_name in FEATURE_NAMES:
                configuration_id = f"E{counter:02d}"
                counter += 1
                started = time.perf_counter()
                search = search_model(
                    model_spec,
                    feature_name,
                    config["features"],
                    train_texts,
                    y_train,
                    train_groups,
                    cv_splits,
                )
                training_seconds = time.perf_counter() - started
                cv_rows.extend(_log_search_candidates(
                    experiment,
                    configuration_id,
                    model_spec.name,
                    feature_name,
                    search.cv_results_,
                    int(search.best_index_),
                    config,
                ))
                best = search.best_estimator_
                scores, score_type, default_threshold = _get_scores(best, validation_texts)
                default_predictions = predictions_from_threshold(scores, default_threshold)
                validation_metrics = calculate_metrics(
                    y_validation,
                    default_predictions,
                    scores,
                    score_type,
                )
                latency = measure_prediction_latency(
                    best,
                    validation_texts[0],
                    repetitions=50,
                    warmup_runs=5,
                )
                batch_latency = measure_batch_latency(
                    best,
                    validation_texts,
                    repetitions=10,
                    warmup_runs=1,
                )
                size_bytes = serialized_size_bytes(best)
                fpr, tpr, _ = roc_curve(y_validation, scores)
                precision, recall, _ = precision_recall_curve(y_validation, scores)
                (figures_dir / f".{configuration_id}_curve.json").write_text(
                    json.dumps({
                        "fpr": fpr.tolist(),
                        "tpr": tpr.tolist(),
                        "precision": precision.tolist(),
                        "recall": recall.tolist(),
                    }),
                    encoding="utf-8",
                )
                row = {
                    "configuration_id": configuration_id,
                    "model": model_spec.name,
                    "feature": feature_name,
                    "best_parameters": _json_params(search.best_params_),
                    "cv_spam_f1": float(search.cv_results_["mean_test_spam_f1"][search.best_index_]),
                    "cv_spam_f1_std": float(search.cv_results_["std_test_spam_f1"][search.best_index_]),
                    "training_seconds": float(training_seconds),
                    "model_size_bytes": int(size_bytes),
                    "validation_inference_p95_ms": float(latency["p95_ms"]),
                    "validation_inference_throughput_per_second": float(latency["throughput_per_second"]),
                    "validation_batch_median_ms": float(batch_latency["median_batch_ms"]),
                    "validation_batch_p95_ms": float(batch_latency["p95_batch_ms"]),
                    "validation_batch_throughput_per_second": float(batch_latency["throughput_per_second"]),
                    "score_type": score_type,
                    **{f"validation_{key}": value for key, value in validation_metrics.items()},
                    "threshold_default": default_threshold,
                    "feature_fit_seconds": feature_metrics[feature_name]["fit_seconds_on_training_only"],
                    "feature_validation_transform_seconds": feature_metrics[feature_name]["validation_transform_seconds"],
                    "feature_count": feature_metrics[feature_name]["training_feature_count"],
                }
                candidates.append({
                    "row": row,
                    "pipeline": best,
                    "scores": scores,
                    "default_threshold": default_threshold,
                    "score_type": score_type,
                    "search": search,
                })
                best_cv = search.cv_results_["mean_test_spam_f1"][search.best_index_]
                best_cv_std = search.cv_results_["std_test_spam_f1"][search.best_index_]
                with mlflow.start_run(
                    experiment_id=experiment.experiment_id,
                    run_name=f"{configuration_id}-validation",
                ):
                    mlflow.set_tags({
                        "configuration_id": configuration_id,
                        "model": model_spec.name,
                        "feature": feature_name,
                        "dataset_version": config["experiment"]["dataset_version"],
                        "stage": "validation_comparison",
                    })
                    mlflow.log_params({
                        "seed": seed,
                        "best_parameters_json": row["best_parameters"],
                        "score_type": score_type,
                    })
                    mlflow.log_metrics({
                        "cv_spam_f1": float(best_cv),
                        "cv_spam_f1_std": float(best_cv_std),
                        "training_seconds": training_seconds,
                        "model_size_bytes": size_bytes,
                        "validation_inference_p95_ms": latency["p95_ms"],
                        "validation_inference_throughput_per_second": latency["throughput_per_second"],
                        "validation_batch_p95_ms": batch_latency["p95_batch_ms"],
                        "validation_spam_f1": validation_metrics["spam_f1"],
                        "validation_spam_recall": validation_metrics["spam_recall"],
                        "validation_false_positive_rate": validation_metrics["false_positive_rate"],
                    })

    # A majority-prior baseline is fixed, not tuned, and uses no test records.
    dummy = build_dummy_classifier(seed)
    dummy.fit(train_texts, y_train)
    dummy_predictions = dummy.predict(validation_texts)
    dummy_metrics = calculate_metrics(y_validation, dummy_predictions)
    dummy_latency = measure_prediction_latency(dummy, validation_texts[0], 50, 5)
    candidates.append({
        "row": {
            "configuration_id": "D00",
            "model": "majority_dummy",
            "feature": "none",
            "best_parameters": _json_params({"strategy": "prior"}),
            "cv_spam_f1": None,
            "cv_spam_f1_std": None,
            "training_seconds": 0.0,
            "model_size_bytes": serialized_size_bytes(dummy),
            "validation_inference_p95_ms": dummy_latency["p95_ms"],
            "validation_inference_throughput_per_second": dummy_latency["throughput_per_second"],
            "score_type": "predicted_label_only",
            **{f"validation_{key}": value for key, value in dummy_metrics.items()},
            "threshold_default": None,
            "feature_fit_seconds": 0.0,
            "feature_count": 0,
        },
        "pipeline": dummy,
        "scores": None,
        "default_threshold": None,
        "score_type": "predicted_label_only",
        "search": None,
    })

    results = pd.DataFrame([candidate["row"] for candidate in candidates])
    results.to_csv(tables_dir / "phase3_validation_results.csv", index=False)
    pd.DataFrame(cv_rows).to_csv(tables_dir / "phase3_cv_search_results.csv", index=False)

    primary = [candidate for candidate in candidates if candidate["row"]["configuration_id"] != "D00"]
    selected = min(
        primary,
        key=lambda candidate: (
            -candidate["row"]["validation_spam_f1"],
            -candidate["row"]["validation_spam_recall"],
            candidate["row"]["validation_false_positive_rate"],
            -candidate["row"]["validation_macro_f1"],
            candidate["row"]["validation_inference_p95_ms"],
            candidate["row"]["model_size_bytes"],
            candidate["row"]["configuration_id"],
        ),
    )
    selected_row = selected["row"]
    selected_pipeline = selected["pipeline"]
    selected_scores = selected["scores"]
    threshold, threshold_metrics = choose_validation_threshold(
        y_validation,
        selected_scores,
        selected["default_threshold"],
    )
    threshold_rows = []
    for candidate_threshold in np.quantile(selected_scores, np.linspace(0, 1, 101)):
        predicted = predictions_from_threshold(selected_scores, float(candidate_threshold))
        values = calculate_metrics(y_validation, predicted)
        threshold_rows.append({
            "threshold": float(candidate_threshold),
            "spam_f1": values["spam_f1"],
            "spam_recall": values["spam_recall"],
            "spam_precision": values["spam_precision"],
            "false_positive_rate": values["false_positive_rate"],
        })
    threshold_frame = pd.DataFrame(threshold_rows).drop_duplicates("threshold")
    threshold_frame.to_csv(tables_dir / "phase3_validation_thresholds.csv", index=False)

    model_path = output_dir / "selected_pipeline.joblib"
    joblib.dump(selected_pipeline, model_path, compress=3)
    model_sha = sha256_file(model_path)
    selected_preds = predictions_from_threshold(selected_scores, threshold)
    final_validation_metrics = calculate_metrics(
        y_validation,
        selected_preds,
        selected_scores,
        selected["score_type"],
    )
    reliability = None
    if selected["score_type"] == "uncalibrated_probability":
        reliability = reliability_data(y_validation, selected_scores)
        (tables_dir / "phase3_validation_reliability.json").write_text(
            json.dumps(reliability, indent=2), encoding="utf-8"
        )

    selected_search = selected["search"]
    assert isinstance(selected_search, GridSearchCV)
    feature_settings = config["features"][selected_row["feature"]]
    fold_distributions = [
        {
            "fold": index + 1,
            "train_records": int(len(train_indices)),
            "train_groups": int(len(set(train_groups[train_indices]))),
            "train_class_counts": _class_counts(y_train[train_indices]),
            "validation_records": int(len(validation_indices)),
            "validation_groups": int(len(set(train_groups[validation_indices]))),
            "validation_class_counts": _class_counts(y_train[validation_indices]),
        }
        for index, (train_indices, validation_indices) in enumerate(cv_splits)
    ]
    model_card_metadata = {
        "model_name": selected_row["model"],
        "feature_configuration": selected_row["feature"],
        "hyperparameters": selected_search.best_params_,
        "score_type": selected["score_type"],
        "default_threshold": selected["default_threshold"],
        "selected_threshold": threshold,
        "threshold_objective": config["validation"]["threshold_objective"],
        "threshold_tie_break": config["validation"]["threshold_tie_break"],
        "calibration": "No post-hoc calibration; probability outputs remain uncalibrated" if reliability else "Not applicable; raw decision score is used.",
    }
    locked = {
        "experiment": "Phase 3 primary historical SMS spam classifier",
        "dataset_version": config["experiment"]["dataset_version"],
        "seed": seed,
        "training_sha256": config["datasets"]["train"]["sha256"],
        "validation_sha256": config["datasets"]["validation"]["sha256"],
        "frozen_test_sha256": config["datasets"]["test"]["sha256"],
        "source_sha256": _source_fingerprints(),
        "dependency_versions": _dependency_versions(),
        "python_version": platform.python_version(),
        "training_rows": len(train),
        "validation_rows": len(validation),
        "training_class_counts": _class_counts(y_train),
        "validation_class_counts": _class_counts(y_validation),
        "group_cv_fold_distributions": fold_distributions,
        "selected_configuration_id": selected_row["configuration_id"],
        "selected_model": selected_row["model"],
        "feature_configuration": selected_row["feature"],
        "feature_settings": feature_settings,
        "hyperparameters": selected_search.best_params_,
        "pipeline_path": str(model_path.relative_to(ROOT)),
        "pipeline_sha256": model_sha,
        "score_type": selected["score_type"],
        "default_threshold": selected["default_threshold"],
        "selected_threshold": threshold,
        "validation_threshold_metrics": threshold_metrics,
        "selection_metric": "validation spam F1 at the default classifier decision boundary",
        "selection_tie_break": [
            "higher validation spam recall",
            "lower validation false-positive rate",
            "higher validation macro F1",
            "lower validation-sample inference P95",
            "smaller serialized pipeline",
            "lexicographically smaller configuration ID",
        ],
        "selection_rationale": (
            "Selected by the predeclared validation-only ordering; frozen test results "
            "were not accessed during selection."
        ),
        "calibration": model_card_metadata["calibration"],
        "test_evaluation_scope": "selected primary configuration only; locked before test access",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "validation_metrics_at_selected_threshold": final_validation_metrics,
        "all_primary_configurations_locked": [
            {
                "configuration_id": candidate["row"]["configuration_id"],
                "model": candidate["row"]["model"],
                "feature": candidate["row"]["feature"],
                "hyperparameters": candidate["search"].best_params_,
            }
            for candidate in primary
        ],
    }
    lock_path = output_dir / "locked_experiment.json"
    lock_path.write_text(json.dumps(locked, indent=2, sort_keys=True, default=str), encoding="utf-8")
    metadata = {
        **model_card_metadata,
        "dataset_version": config["experiment"]["dataset_version"],
        "training_date_utc": datetime.now(timezone.utc).isoformat(),
        "dependency_versions": _dependency_versions(),
        "python_version": platform.python_version(),
        "pipeline_sha256": model_sha,
        "training_duration_seconds": selected_row["training_seconds"],
        "selection_rationale": locked["selection_rationale"],
        "label_mapping": config["data"]["label_mapping"],
    }
    (output_dir / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True, default=str), encoding="utf-8"
    )
    _feature_weight_summary(selected_pipeline).to_csv(
        tables_dir / "phase3_global_feature_weight_summary.csv", index=False
    )

    _write_validation_figures(
        results,
        {"threshold": threshold},
        threshold_frame,
        selected_scores,
        y_validation,
        selected["score_type"],
        reliability,
        figures_dir,
    )
    _write_training_reports(
        config,
        results,
        selected_row,
        selected_search.best_params_,
        locked,
        feature_metrics,
        _class_counts(y_train),
        _class_counts(y_validation),
        fold_distributions,
        process.memory_info().rss - rss_before,
        time.process_time() - cpu_before,
    )
    for candidate in primary:
        for path in figures_dir.glob(f".{candidate['row']['configuration_id']}_curve.json"):
            path.unlink()
    with mlflow.start_run(
        experiment_id=experiment.experiment_id,
        run_name=f"{selected_row['configuration_id']}-locked-selection",
    ):
        mlflow.set_tags({
            "selected_primary_model": "true",
            "stage": "validation_locked",
            "dataset_version": config["experiment"]["dataset_version"],
        })
        mlflow.log_params({
            "configuration_id": selected_row["configuration_id"],
            "model": selected_row["model"],
            "feature": selected_row["feature"],
            "hyperparameters_json": _json_params(selected_search.best_params_),
            "threshold": threshold,
            "score_type": selected["score_type"],
        })
        mlflow.log_metrics({
            "validation_spam_f1_selected_threshold": final_validation_metrics["spam_f1"],
            "validation_spam_recall_selected_threshold": final_validation_metrics["spam_recall"],
            "validation_false_positive_rate_selected_threshold": final_validation_metrics["false_positive_rate"],
        })
        mlflow.log_artifact(str(lock_path))

    return {
        "selected_configuration_id": selected_row["configuration_id"],
        "selected_model": selected_row["model"],
        "selected_feature": selected_row["feature"],
        "selected_threshold": threshold,
        "pipeline_sha256": model_sha,
        "lock_path": str(lock_path),
        "validation_rows": len(validation),
        "training_rows": len(train),
        "cpu_seconds": float(time.process_time() - cpu_before),
        "rss_delta_bytes": int(process.memory_info().rss - rss_before),
    }


def _measure_features(
    transformer: Any,
    train_texts: list[str],
    validation_texts: list[str],
) -> dict[str, float]:
    from ml.evaluation.benchmark import measure_feature_extraction
    return measure_feature_extraction(transformer, train_texts, validation_texts)


def _dependency_versions() -> dict[str, str]:
    from importlib.metadata import PackageNotFoundError, version
    names = [
        "numpy", "pandas", "scikit-learn", "scipy", "joblib", "mlflow",
        "matplotlib", "seaborn", "psutil", "pytest", "dvc", "PyYAML",
    ]
    versions: dict[str, str] = {}
    for name in names:
        try:
            versions[name] = version(name)
        except PackageNotFoundError:
            continue
    return versions


def _write_training_reports(
    config: dict[str, Any],
    results: pd.DataFrame,
    selected_row: dict[str, Any],
    selected_parameters: dict[str, Any],
    locked: dict[str, Any],
    feature_metrics: dict[str, dict[str, float]],
    training_class_counts: dict[str, int],
    validation_class_counts: dict[str, int],
    fold_distributions: list[dict[str, Any]],
    rss_delta: int,
    cpu_seconds: float,
) -> None:
    reports_dir = ROOT / "reports/evidence"
    reports_dir.mkdir(parents=True, exist_ok=True)
    result_rows = results.to_dict(orient="records")
    table = [
        "| ID | Model | Features | CV spam F1 | Validation spam F1 | Precision | Recall | FPR | Train s | Model B | Single P95 ms | Batch P95 ms |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in result_rows:
        table.append(
            f"| {row['configuration_id']} | {row['model']} | {row['feature']} | "
            f"{row['cv_spam_f1'] if row['cv_spam_f1'] is not None else '—'} | "
            f"{row['validation_spam_f1']} | {row['validation_spam_precision']} | "
            f"{row['validation_spam_recall']} | {row['validation_false_positive_rate']} | "
            f"{row['training_seconds']} | {row['model_size_bytes']} | "
            f"{row['validation_inference_p95_ms']} | {row.get('validation_batch_p95_ms', '—')} |"
        )
    (reports_dir / "model_training_report.md").write_text(
        "# Model Training Report\n\n"
        "Nine primary pipelines were selected by three-fold `StratifiedGroupKFold` on the training partition. "
        "The vectorizers were refitted inside each CV fold and on the complete training partition only. "
        "The validation partition was used only for comparison and threshold selection. "
        "No test records were loaded by this training stage.\n\n"
        "## Hardware and runtime\n\n"
        f"- Python: {platform.python_version()}; OS: {platform.platform()}; "
        f"CPU: {platform.processor()}; logical CPUs: {os.cpu_count()}; "
        f"system RAM: {psutil.virtual_memory().total} bytes.\n"
        f"- CPU seconds measured for training stage: {cpu_seconds:.3f}.\n"
        f"- Process RSS change: {rss_delta} bytes.\n"
        "- Latency boundary: in-process scikit-learn `predict`, excluding API, database, serialization, cold start and client/network time. "
        "Single-message figures use one validation message, 5 warm-ups and 50 measured repeats; batch figures use the complete "
        "validation partition, 1 warm-up and 10 measured repeats. This is a model benchmark, not the provisional concurrent API workload.\n"
        f"- Seed: {config['experiment']['seed']}; grouped folds: {config['validation']['cv_splits']}.\n\n"
        f"- Training labels (ham/spam): {training_class_counts['ham']}/{training_class_counts['spam']}; "
        f"validation labels (ham/spam): {validation_class_counts['ham']}/{validation_class_counts['spam']}.\n"
        "- Fold record/group/class distributions:\n"
        + "\n".join(
            f"  - Fold {fold['fold']}: train {fold['train_records']} records / "
            f"{fold['train_groups']} groups (`{_json_params(fold['train_class_counts'])}`); "
            f"validation {fold['validation_records']} records / {fold['validation_groups']} groups "
            f"(`{_json_params(fold['validation_class_counts'])}`)."
            for fold in fold_distributions
        )
        + "\n\n"
        "## Validation comparison\n\n" + "\n".join(table) + "\n\n"
        "Feature fit and validation-transform timings are reported in `phase3_validation_results.csv`. "
        "All experiment configuration and model-selection outputs are local; logged artifacts exclude message content.\n",
        encoding="utf-8",
    )
    (reports_dir / "model_selection_report.md").write_text(
        "# Model Selection Report\n\n"
        f"- Selected primary configuration: **{selected_row['configuration_id']}** "
        f"({selected_row['model']} + {selected_row['feature']} TF-IDF).\n"
        f"- Hyperparameters: `{_json_params(selected_parameters)}`.\n"
        f"- Selection used validation spam F1 at the default model boundary, with deterministic tie-breaks for "
        "recall, false-positive rate, macro F1, inference latency, model size and configuration ID.\n"
        f"- Default threshold: `{locked['default_threshold']}`; validation-selected threshold: "
        f"`{locked['selected_threshold']}` on `{locked['score_type']}`.\n"
        f"- Calibration: {locked['calibration']}\n"
        "- The test partition was not inspected during model or threshold selection. The lock file was saved before evaluation.\n\n"
        f"- Training class counts (ham/spam): `{training_class_counts['ham']}/{training_class_counts['spam']}`.\n"
        f"- Validation class counts (ham/spam): `{validation_class_counts['ham']}/{validation_class_counts['spam']}`.\n"
        "## Training-only feature extraction timings\n\n"
        + "\n".join(
            f"- {name}: fit {values['fit_seconds_on_training_only']:.6f}s; "
            f"validation transform {values['validation_transform_seconds']:.6f}s; "
            f"{int(values['training_feature_count'])} features."
            for name, values in feature_metrics.items()
        )
        + "\n",
        encoding="utf-8",
    )
    (reports_dir / "model_card.md").write_text(
        "# Phase 3 SMS Spam Classifier — Model Card\n\n"
        "## Intended use\n\n"
        "Research prototype for historical SMS spam classification and reproducible baseline comparison. "
        "It is not a banking-fraud detector, transaction control, identity/authenticity verifier, or substitute "
        "for contacting a bank through a trusted channel.\n\n"
        "## Model and data\n\n"
        f"- Selected validation configuration: {selected_row['configuration_id']} "
        f"({selected_row['model']} with {selected_row['feature']} TF-IDF).\n"
        f"- Hyperparameters: `{_json_params(selected_parameters)}`.\n"
        f"- Dataset: UCI SMS Spam Collection, version `{config['experiment']['dataset_version']}`; "
        f"{config['datasets']['train']['rows']} train and {config['datasets']['validation']['rows']} validation rows.\n"
        f"- Input: privacy-redacted SMS text only; training excludes URL structural features and metadata.\n"
        "- Target: source ham/spam label, not a financial-fraud outcome.\n"
        "- Training/selection: train-only grouped cross-validation; validation-only model/threshold choice; "
        "the test set is reserved for the locked evaluation stage.\n\n"
        "## Output interpretation\n\n"
        f"- Score type: {locked['score_type']}.\n"
        f"- Default boundary: {locked['default_threshold']}; selected validation boundary: {locked['selected_threshold']}.\n"
        f"- Calibration: {locked['calibration']}\n"
        "- A spam prediction is not a probability of banking fraud. A ham prediction is not proof that a message is safe.\n\n"
        "## Limitations and review\n\n"
        "- Historical SMS data may not represent contemporary language, channels, populations or banking messages.\n"
        "- The available contemporary IMC25 labels are not independently verified as a compatible binary target; only descriptive predictions are planned.\n"
        "- No representative financial-fraud ground truth or human impact evaluation is established.\n"
        "- Formal academic approval, source-rights review, privacy review and human review remain outstanding.\n"
        "- This model card records technical scope and limitations; it does not claim independent human verification.\n",
        encoding="utf-8",
    )
