"""Group-aware hyperparameter selection on the training partition."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold

from .features import build_pipeline
from .model_factory import ModelSpec


def build_group_cv(
    labels: np.ndarray,
    group_ids: np.ndarray,
    seed: int,
    n_splits: int,
) -> list[tuple[np.ndarray, np.ndarray]]:
    splitter = StratifiedGroupKFold(
        n_splits=n_splits,
        shuffle=True,
        random_state=seed,
    )
    dummy_x = np.zeros((len(labels), 1))
    splits = list(splitter.split(dummy_x, labels, group_ids))
    for train_indices, validation_indices in splits:
        train_groups = set(group_ids[train_indices])
        validation_groups = set(group_ids[validation_indices])
        if train_groups & validation_groups:
            raise AssertionError("Duplicate-connected groups crossed a CV fold boundary.")
        if set(labels[train_indices]) != {0, 1} or set(labels[validation_indices]) != {0, 1}:
            raise ValueError("A group-aware CV fold does not contain both classes.")
    return splits


def _parameter_key(parameters: dict[str, Any]) -> str:
    return json.dumps(parameters, sort_keys=True, default=str)


def deterministic_refit_index(cv_results: dict[str, Any]) -> int:
    candidates = range(len(cv_results["params"]))
    return min(
        candidates,
        key=lambda index: (
            -float(cv_results["mean_test_spam_f1"][index]),
            float(cv_results["std_test_spam_f1"][index]),
            _parameter_key(cv_results["params"][index]),
        ),
    )


def search_model(
    model_spec: ModelSpec,
    feature_name: str,
    feature_config: dict[str, Any],
    train_texts: list[str],
    train_labels: np.ndarray,
    train_groups: np.ndarray,
    cv_splits: list[tuple[np.ndarray, np.ndarray]],
) -> GridSearchCV:
    pipeline = build_pipeline(feature_name, feature_config, model_spec.estimator)
    search = GridSearchCV(
        estimator=pipeline,
        param_grid=model_spec.parameter_grid,
        scoring={"spam_f1": "f1", "macro_f1": "f1_macro"},
        refit=deterministic_refit_index,
        cv=cv_splits,
        n_jobs=1,
        return_train_score=False,
        error_score="raise",
    )
    search.fit(train_texts, train_labels, groups=train_groups)
    return search
