"""Repeatable CPU inference and feature-extraction measurements."""

from __future__ import annotations

import pickle
import time
from typing import Any

import numpy as np


def serialized_size_bytes(model: Any) -> int:
    return len(pickle.dumps(model, protocol=pickle.HIGHEST_PROTOCOL))


def measure_prediction_latency(
    model: Any,
    sample_text: str,
    repetitions: int = 200,
    warmup_runs: int = 10,
) -> dict[str, float]:
    for _ in range(warmup_runs):
        model.predict([sample_text])
    timings = []
    for _ in range(repetitions):
        started = time.perf_counter()
        model.predict([sample_text])
        timings.append((time.perf_counter() - started) * 1000)
    values = np.asarray(timings, dtype=float)
    total_seconds = float(values.sum() / 1000)
    return {
        "repetitions": float(repetitions),
        "median_ms": float(np.median(values)),
        "p95_ms": float(np.quantile(values, 0.95)),
        "p99_ms": float(np.quantile(values, 0.99)),
        "throughput_per_second": float(repetitions / total_seconds) if total_seconds else 0.0,
    }


def measure_batch_latency(
    model: Any,
    texts: list[str],
    repetitions: int = 20,
    warmup_runs: int = 2,
) -> dict[str, float]:
    if not texts:
        raise ValueError("A non-empty validation batch is required for benchmarking.")
    for _ in range(warmup_runs):
        model.predict(texts)
    timings = []
    for _ in range(repetitions):
        started = time.perf_counter()
        model.predict(texts)
        timings.append(time.perf_counter() - started)
    values = np.asarray(timings, dtype=float)
    median_seconds = float(np.median(values))
    return {
        "batch_size": float(len(texts)),
        "median_batch_ms": median_seconds * 1000,
        "p95_batch_ms": float(np.quantile(values, 0.95) * 1000),
        "throughput_per_second": float(len(texts) / median_seconds) if median_seconds else 0.0,
    }


def measure_feature_extraction(
    transformer: Any,
    training_texts: list[str],
    validation_texts: list[str],
) -> dict[str, float]:
    import time

    started = time.perf_counter()
    train_matrix = transformer.fit_transform(training_texts)
    fit_seconds = time.perf_counter() - started
    started = time.perf_counter()
    validation_matrix = transformer.transform(validation_texts)
    transform_seconds = time.perf_counter() - started
    return {
        "fit_seconds_on_training_only": float(fit_seconds),
        "validation_transform_seconds": float(transform_seconds),
        "training_feature_count": float(train_matrix.shape[1]),
        "validation_rows_transformed": float(validation_matrix.shape[0]),
    }
