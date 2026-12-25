from __future__ import annotations

import numpy as np
import pytest
from sklearn.naive_bayes import MultinomialNB

from ml.inference.predictor import SmsSpamPredictor
from ml.training.model_selection import (
    build_group_cv,
    deterministic_refit_index,
    search_model,
)
from ml.training.model_factory import ModelSpec


def test_group_cv_keeps_duplicate_components_within_each_fold():
    labels = np.array([0, 0, 1, 1] * 6)
    groups = np.array([f"group-{index // 2}" for index in range(len(labels))])
    folds = build_group_cv(labels, groups, seed=42, n_splits=3)
    for train_indices, validation_indices in folds:
        assert set(groups[train_indices]).isdisjoint(set(groups[validation_indices]))
        assert set(labels[train_indices]) == {0, 1}
        assert set(labels[validation_indices]) == {0, 1}


def test_group_cv_rejects_fold_without_both_classes():
    labels = np.array([0, 0, 0, 0, 1, 1])
    groups = np.array(["a", "a", "b", "b", "c", "c"])
    with pytest.warns(UserWarning, match="least populated class"):
        with pytest.raises(ValueError, match="both classes"):
            build_group_cv(labels, groups, seed=42, n_splits=3)


def test_refit_ties_are_deterministic():
    results = {
        "params": [
            {"classifier__C": 1.0},
            {"classifier__C": 0.1},
            {"classifier__C": 10.0},
        ],
        "mean_test_spam_f1": np.array([0.8, 0.8, 0.8]),
        "std_test_spam_f1": np.array([0.1, 0.05, 0.05]),
    }
    assert deterministic_refit_index(results) == 1


def test_search_fits_vectorizer_inside_grouped_cv():
    texts = [
        "free prize claim now", "free prize claim today",
        "meeting schedule tomorrow", "meeting schedule today",
        "claim cash reward", "claim cash bonus",
        "project meeting notes", "project meeting agenda",
        "urgent free voucher", "urgent free gift",
        "work plan update", "work plan review",
        "bonus prize claim", "bonus reward claim",
        "team meeting tomorrow", "team meeting next week",
        "cash voucher offer", "cash gift offer",
        "office planning notes", "office planning review",
        "free ticket claim", "free ticket reward",
        "weekly work summary", "weekly work agenda",
    ]
    labels = np.repeat(np.array([1, 0] * 6), 2)
    groups = np.array([f"group-{index // 2}" for index in range(len(texts))])
    folds = build_group_cv(labels, groups, seed=42, n_splits=3)
    spec = ModelSpec(
        "naive_bayes",
        MultinomialNB(),
        {"classifier__alpha": [0.1, 1.0]},
    )
    result = search_model(
        spec,
        "word",
        {
            "word": {
                "analyzer": "word",
                "ngram_range": [1, 2],
                "min_df": 1,
                "max_features": 100,
                "sublinear_tf": True,
                "lowercase": True,
            }
        },
        texts,
        labels,
        groups,
        folds,
    )
    assert result.best_estimator_.named_steps["features"].vocabulary_


class _FakeClassifier:
    def predict_proba(self, texts):
        self.last_input = texts
        return np.array([[0.8, 0.2]])


class _FakePipeline:
    def __init__(self):
        self.named_steps = {"classifier": _FakeClassifier()}

    def predict_proba(self, texts):
        return self.named_steps["classifier"].predict_proba(texts)


def test_predictor_redacts_sensitive_message_before_inference():
    pipeline = _FakePipeline()
    predictor = SmsSpamPredictor(
        pipeline,
        {
            "score_type": "uncalibrated_probability",
            "selected_threshold": 0.5,
            "model_name": "test",
            "dataset_version": "fixture",
            "calibration": "uncalibrated",
        },
    )
    result = predictor.analyse("Call +44 1234 567890 and visit https://example.test/offer")
    submitted = pipeline.named_steps["classifier"].last_input[0]
    assert "1234" not in submitted
    assert "https://" not in submitted
    assert result["prediction"] == "ham"


def test_predictor_rejects_invalid_message_input():
    predictor = SmsSpamPredictor(
        _FakePipeline(),
        {
            "score_type": "uncalibrated_probability",
            "selected_threshold": 0.5,
            "model_name": "test",
            "dataset_version": "fixture",
            "calibration": "uncalibrated",
        },
    )
    with pytest.raises(ValueError, match="must not be empty"):
        predictor.analyse(" ")
    with pytest.raises(ValueError, match="10,000-character"):
        predictor.analyse("x" * 10_001)
