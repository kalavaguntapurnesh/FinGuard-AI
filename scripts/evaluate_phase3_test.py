from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.evaluation.calibration import reliability_data
from ml.evaluation.metrics import (
    calculate_metrics,
    group_bootstrap_intervals,
    predictions_from_threshold,
    require_binary_label_compatibility,
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_counts(counts: dict[str, int]) -> str:
    return f"ham {counts['ham']}, spam {counts['spam']}"


def load_inputs() -> tuple[dict, dict, pd.DataFrame, object]:
    config = yaml.safe_load((ROOT / "configs/phase3_ml.yaml").read_text(encoding="utf-8"))
    output_dir = ROOT / config["experiment"]["output_dir"]
    lock_path = output_dir / "locked_experiment.json"
    if not lock_path.is_file():
        raise FileNotFoundError("The locked validation selection is required before test evaluation.")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock.get("test_evaluation_scope") != "selected primary configuration only; locked before test access":
        raise ValueError("The model lock does not declare the expected frozen-test scope.")

    test_config = config["datasets"]["test"]
    test_path = ROOT / test_config["path"]
    actual_sha = file_sha256(test_path)
    if actual_sha != test_config["sha256"]:
        raise ValueError(f"Frozen test checksum mismatch: {actual_sha}")
    model_path = ROOT / lock["pipeline_path"]
    if file_sha256(model_path) != lock["pipeline_sha256"]:
        raise ValueError("Selected model artifact checksum does not match the lock.")

    manifest = json.loads(
        (ROOT / config["datasets"]["test_manifest"]).read_text(encoding="utf-8")
    )
    if manifest["frozen_test_sha256"] != actual_sha:
        raise ValueError("Split manifest and frozen test file checksums disagree.")
    test = pd.read_csv(test_path, dtype={"redacted_text": "string"})
    if test["record_id"].duplicated().any():
        raise ValueError("Frozen test contains duplicate record IDs.")
    expected_test_ids = {
        record_id for record_id, assignment in manifest["record_split_assignments"].items()
        if assignment == "test"
    }
    if set(test["record_id"]) != expected_test_ids:
        raise ValueError("Frozen test record IDs do not match the split manifest.")
    expected_group_ids = manifest["duplicate_group_assignments"]
    groups = test["record_id"].map(expected_group_ids)
    if groups.isna().any() or not np.array_equal(
        groups.astype(str).to_numpy(),
        test["duplicate_group_id"].astype(str).to_numpy(),
    ):
        raise ValueError("Frozen test duplicate groups do not match the split manifest.")
    group_splits: dict[str, set[str]] = {}
    for record_id, group_id in manifest["duplicate_group_assignments"].items():
        assignment = manifest["record_split_assignments"].get(record_id)
        group_splits.setdefault(group_id, set()).add(assignment)
    if any(len(assignments) != 1 for assignments in group_splits.values()):
        raise ValueError("A duplicate-connected component crosses split assignments.")
    if any(group_splits[group_id] != {"test"} for group_id in groups.astype(str)):
        raise ValueError("A frozen test duplicate component is assigned outside the test partition.")
    require_binary_label_compatibility(test["label"].astype(int))
    return config, lock, test, joblib.load(model_path)


def _test_metrics(
    config: dict,
    lock: dict,
    test: pd.DataFrame,
    model: object,
) -> dict:
    text_column = config["data"]["text_column"]
    labels = test[config["data"]["label_column"]].astype(int).to_numpy()
    texts = test[text_column].astype(str).tolist()
    threshold = float(lock["selected_threshold"])
    if lock["score_type"] == "uncalibrated_probability":
        scores = model.predict_proba(texts)[:, 1]
    elif lock["score_type"] == "decision_score":
        scores = model.decision_function(texts)
    else:
        raise ValueError(f"Unsupported locked score type: {lock['score_type']}")
    predictions = predictions_from_threshold(scores, threshold)
    metrics = calculate_metrics(labels, predictions, scores, lock["score_type"])
    intervals = group_bootstrap_intervals(
        labels,
        predictions,
        test["duplicate_group_id"].astype(str).to_numpy(),
        replicates=int(config["validation"]["bootstrap_replicates"]),
        seed=int(config["experiment"]["seed"]),
    )
    metrics["group_bootstrap_95_ci"] = intervals
    metrics["threshold"] = threshold
    metrics["test_sha256"] = config["datasets"]["test"]["sha256"]
    metrics["configuration_id"] = lock["selected_configuration_id"]
    metrics["model"] = lock["selected_model"]
    metrics["feature"] = lock["feature_configuration"]
    if lock["score_type"] == "uncalibrated_probability":
        metrics["reliability"] = reliability_data(labels, scores)
    return metrics


def _evaluate_contemporary(config: dict, lock: dict, model: object, tables: Path) -> pd.DataFrame:
    rows = []
    threshold = float(lock["selected_threshold"])
    for cohort_name in ("contemporary_english", "contemporary_banking"):
        cohort = config["datasets"][cohort_name]
        path = ROOT / cohort["path"]
        actual_sha = file_sha256(path)
        if actual_sha != cohort["sha256"]:
            raise ValueError(f"{cohort_name} cohort checksum mismatch: {actual_sha}")
        frame = pd.read_csv(path, usecols=["redacted_text"], dtype={"redacted_text": "string"})
        if frame["redacted_text"].isna().any():
            raise ValueError(f"{cohort_name} cohort lacks usable redacted text.")
        texts = frame["redacted_text"].astype(str).tolist()
        if lock["score_type"] == "uncalibrated_probability":
            scores = model.predict_proba(texts)[:, 1]
        elif lock["score_type"] == "decision_score":
            scores = model.decision_function(texts)
        else:
            raise ValueError(f"Unsupported locked score type: {lock['score_type']}")
        predictions = predictions_from_threshold(scores, threshold)
        rows.append({
            "cohort": cohort_name,
            "records": len(frame),
            "predicted_spam": int(predictions.sum()),
            "predicted_ham": int((predictions == 0).sum()),
            "predicted_spam_fraction": float(predictions.mean()) if len(predictions) else None,
            "score_p05": float(np.quantile(scores, 0.05)) if len(scores) else None,
            "score_median": float(np.median(scores)) if len(scores) else None,
            "score_p95": float(np.quantile(scores, 0.95)) if len(scores) else None,
            "source_label_compatibility": "unresolved; prediction behavior only",
            "cohort_sha256": actual_sha,
        })
    results = pd.DataFrame(rows)
    results.to_csv(tables / "phase3_contemporary_prediction_summary.csv", index=False)
    return results


def _write_test_figures(metrics: dict, contemporary: pd.DataFrame, figures: Path) -> None:
    import matplotlib.pyplot as plt
    import seaborn as sns
    from sklearn.metrics import ConfusionMatrixDisplay

    figures.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    matrix = np.array([[metrics["tn"], metrics["fp"]], [metrics["fn"], metrics["tp"]]])
    fig, axis = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(matrix, display_labels=["ham", "spam"]).plot(
        ax=axis, cmap="Blues", colorbar=False
    )
    axis.set_title("Frozen test confusion matrix")
    fig.tight_layout()
    fig.savefig(figures / "phase3_test_confusion_matrix.png", dpi=180)
    fig.savefig(figures / "phase3_test_confusion_matrix.pdf")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(7, 4))
    sns.barplot(
        data=contemporary,
        x="cohort",
        y="predicted_spam_fraction",
        ax=axis,
    )
    axis.set_ylim(0, 1)
    axis.set_ylabel("Predicted spam fraction")
    axis.set_title("Contemporary cohorts: descriptive predictions only")
    fig.tight_layout()
    fig.savefig(figures / "phase3_contemporary_prediction_behavior.png", dpi=180)
    fig.savefig(figures / "phase3_contemporary_prediction_behavior.pdf")
    plt.close(fig)


def main() -> None:
    config, lock, test, model = load_inputs()
    metrics = _test_metrics(config, lock, test, model)
    tables = ROOT / config["experiment"]["evaluation_metrics_dir"]
    figures = ROOT / config["experiment"]["evaluation_figures_dir"]
    tables.mkdir(parents=True, exist_ok=True)
    (tables / "phase3_locked_test_metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True), encoding="utf-8"
    )
    flat_metrics = {key: value for key, value in metrics.items() if not isinstance(value, (dict, list))}
    pd.DataFrame([flat_metrics]).to_csv(tables / "phase3_locked_test_metrics.csv", index=False)
    contemporary = _evaluate_contemporary(config, lock, model, tables)
    _write_test_figures(metrics, contemporary, figures)

    mlflow.set_tracking_uri((ROOT / config["experiment"]["tracking_uri"]).resolve().as_uri())
    experiment = mlflow.set_experiment(config["experiment"]["evaluation_experiment"])
    with mlflow.start_run(run_name=f"{lock['selected_configuration_id']}-frozen-test", experiment_id=experiment.experiment_id):
        mlflow.set_tags({
            "stage": "locked_test_evaluation",
            "configuration_id": lock["selected_configuration_id"],
            "dataset_version": config["experiment"]["dataset_version"],
        })
        mlflow.log_params({
            "test_sha256": metrics["test_sha256"],
            "threshold": metrics["threshold"],
            "score_type": lock["score_type"],
        })
        mlflow.log_metrics({
            key: float(value)
            for key, value in metrics.items()
            if isinstance(value, (float, int)) and key not in {"support", "ham_support", "spam_support"}
        })
        mlflow.log_artifact(str(tables / "phase3_locked_test_metrics.json"))

    report_path = ROOT / "reports/evidence/model_evaluation_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        "# Model Evaluation Report\n\n"
        "The test evaluation uses only the locked primary model and validation-selected threshold. "
        "The test partition is opened only after `locked_experiment.json` is written and checksum-verified. "
        "The locked stage can be rerun to verify reproducibility; no test result is used to select a model, "
        "feature representation, hyperparameter or threshold.\n\n"
        f"- Selected model/configuration: {lock['selected_model']} / {lock['selected_configuration_id']}.\n"
        f"- Frozen test: {metrics['support']} records; SHA-256 `{metrics['test_sha256']}`.\n"
        f"- Spam precision: {metrics['spam_precision']:.4f}; recall: {metrics['spam_recall']:.4f}; "
        f"F1: {metrics['spam_f1']:.4f}; false-positive rate: {metrics['false_positive_rate']:.4f}.\n"
        f"- Accuracy: {metrics['accuracy']:.4f}; macro F1: {metrics['macro_f1']:.4f}; "
        f"ROC-AUC: {metrics['roc_auc']:.4f}; average precision: {metrics['average_precision']:.4f}.\n"
        f"- Confusion matrix: TN={metrics['tn']}, FP={metrics['fp']}, "
        f"FN={metrics['fn']}, TP={metrics['tp']}.\n"
        f"- Group-bootstrap intervals: `{json.dumps(metrics['group_bootstrap_95_ci'], sort_keys=True)}`.\n"
        "- These results measure SMS spam classification on the UCI distribution, not verified banking fraud detection.\n"
        "- Contemporary IMC25 summaries are descriptive prediction behavior only; label compatibility is unresolved. "
        "No accuracy, precision, recall or false-positive metric is calculated for those cohorts.\n",
        encoding="utf-8",
    )
    evidence_path = ROOT / "reports/evidence/phase3_validation.md"
    evidence_path.write_text(
        "# Phase 3 Validation Evidence\n\n"
        "## Data integrity and protocol\n\n"
        f"- Train: {config['datasets']['train']['rows']} records; SHA-256 "
        f"`{config['datasets']['train']['sha256']}`.\n"
        f"- Validation: {config['datasets']['validation']['rows']} records; SHA-256 "
        f"`{config['datasets']['validation']['sha256']}`.\n"
        f"- Frozen test: {metrics['support']} records; SHA-256 `{metrics['test_sha256']}`.\n"
        f"- Dataset version: `{config['experiment']['dataset_version']}`; seed: `{config['experiment']['seed']}`.\n"
        f"- Train ham/spam: `{lock['training_class_counts']['ham']}/{lock['training_class_counts']['spam']}`; "
        f"validation ham/spam: `{lock['validation_class_counts']['ham']}/{lock['validation_class_counts']['spam']}`; "
        f"test ham/spam: `{metrics['ham_support']}/{metrics['spam_support']}`.\n"
        "- Grouped-CV folds (train and validation record counts/class counts): "
        + "; ".join(
            f"{fold['fold']}: {fold['train_records']} "
            f"({_json_counts(fold['train_class_counts'])}) / "
            f"{fold['validation_records']} ({_json_counts(fold['validation_class_counts'])})"
            for fold in lock["group_cv_fold_distributions"]
        )
        + ".\n"
        "- Training uses three-fold StratifiedGroupKFold; group isolation and two-class presence are checked for each fold.\n"
        "- The test checksum, manifest assignments, record IDs and duplicate-group assignments were verified before scoring.\n"
        "- TF-IDF is fitted within training-fold pipelines only. Model selection and threshold selection use validation only.\n"
        "- The model/threshold lock and model checksum are saved before the frozen test partition is read.\n"
        "- The locked evaluation stage can be repeated from the same configuration and checksum; test outcomes are not a model-selection input.\n\n"
        "## Locked historical SMS result\n\n"
        f"- Locked model: {lock['selected_model']} + {lock['feature_configuration']} TF-IDF "
        f"({lock['selected_configuration_id']}); score type `{lock['score_type']}`; "
        f"threshold `{lock['selected_threshold']}`.\n"
        f"- Test: spam precision {metrics['spam_precision']:.4f}, recall {metrics['spam_recall']:.4f}, "
        f"F1 {metrics['spam_f1']:.4f}, FPR {metrics['false_positive_rate']:.4f}, "
        f"accuracy {metrics['accuracy']:.4f}, macro F1 {metrics['macro_f1']:.4f}, "
        f"ROC-AUC {metrics['roc_auc']:.4f}, average precision {metrics['average_precision']:.4f}.\n"
        f"- Group bootstrap 95% intervals: `{json.dumps(metrics['group_bootstrap_95_ci'], sort_keys=True)}`.\n"
        "- Results estimate historical SMS spam classification only. They are not banking-fraud detection metrics.\n\n"
        "## Contemporary generalisation and limitations\n\n"
        f"- English IMC25 records summarized: {int(contemporary.iloc[0]['records'])}; "
        f"banking-category records summarized: {int(contemporary.iloc[1]['records'])}.\n"
        "- IMC25 labels are not independently verified as a compatible binary target. Only aggregate predictions and score distributions are reported; "
        "no accuracy, precision, recall or false-positive metric is computed.\n"
        "- Synthetic cases are excluded from training, tuning and reported real-world metrics.\n"
        "- Formal academic approval, source-rights/privacy review, and human/participant review remain outstanding.\n"
        "- System/API latency, concurrency, failure recovery, deployment and the financial-risk hybrid are not evaluated in Phase 3.\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "test_metrics": flat_metrics,
        "contemporary_predictions": contemporary.to_dict(orient="records"),
        "test_report": str(report_path),
        "phase3_validation_evidence": str(evidence_path),
    }, indent=2))


if __name__ == "__main__":
    main()
