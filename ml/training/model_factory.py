"""Small, explicit estimator and search-space factory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC


@dataclass(frozen=True)
class ModelSpec:
    name: str
    estimator: Any
    parameter_grid: dict[str, list[Any]]


def build_model_specs(config: dict[str, Any]) -> list[ModelSpec]:
    settings = config["models"]
    return [
        ModelSpec(
            "naive_bayes",
            MultinomialNB(),
            {"classifier__alpha": list(settings["naive_bayes"]["alpha"])},
        ),
        ModelSpec(
            "linear_svm",
            LinearSVC(
                max_iter=int(settings["linear_svm"]["max_iter"]),
                random_state=int(config["experiment"]["seed"]),
            ),
            {
                "classifier__C": list(settings["linear_svm"]["C"]),
                "classifier__class_weight": list(settings["linear_svm"]["class_weight"]),
            },
        ),
        ModelSpec(
            "logistic_regression",
            LogisticRegression(
                solver=settings["logistic_regression"]["solver"],
                max_iter=int(settings["logistic_regression"]["max_iter"]),
                random_state=int(config["experiment"]["seed"]),
            ),
            {
                "classifier__C": list(settings["logistic_regression"]["C"]),
                "classifier__class_weight": list(settings["logistic_regression"]["class_weight"]),
            },
        ),
    ]


def build_dummy_classifier(seed: int) -> DummyClassifier:
    return DummyClassifier(strategy="prior", random_state=seed)
