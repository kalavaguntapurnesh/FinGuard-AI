"""Train-only TF-IDF feature construction for Phase 3."""

from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline


def _vectorizer(settings: dict[str, Any]) -> TfidfVectorizer:
    return TfidfVectorizer(
        analyzer=settings["analyzer"],
        ngram_range=tuple(settings["ngram_range"]),
        min_df=int(settings["min_df"]),
        max_features=int(settings["max_features"]),
        sublinear_tf=bool(settings["sublinear_tf"]),
        lowercase=bool(settings["lowercase"]),
        strip_accents=None,
        stop_words=None,
    )


def build_feature_transformer(
    feature_name: str,
    feature_config: dict[str, Any],
) -> TfidfVectorizer | FeatureUnion:
    if feature_name in {"word", "char"}:
        return _vectorizer(feature_config[feature_name])
    if feature_name == "combined":
        return FeatureUnion([
            ("word", _vectorizer(feature_config["combined"]["word"])),
            ("char", _vectorizer(feature_config["combined"]["char"])),
        ])
    raise ValueError(f"Unsupported feature configuration: {feature_name}")


def build_pipeline(
    feature_name: str,
    feature_config: dict[str, Any],
    classifier: Any,
) -> Pipeline:
    return Pipeline([
        ("features", build_feature_transformer(feature_name, feature_config)),
        ("classifier", classifier),
    ])
