"""Calibration diagnostics for uncalibrated classifier probability outputs."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import numpy as np
from sklearn.calibration import calibration_curve


def reliability_data(
    y_true: Iterable[int],
    probabilities: Iterable[float],
    bins: int = 10,
) -> dict[str, Any]:
    truth = np.asarray(list(y_true), dtype=int)
    values = np.asarray(list(probabilities), dtype=float)
    observed, predicted = calibration_curve(
        truth,
        values,
        n_bins=bins,
        strategy="quantile",
        pos_label=1,
    )
    return {
        "observed_fraction_positive": observed.tolist(),
        "mean_predicted_probability": predicted.tolist(),
        "bins": int(len(observed)),
        "status": "uncalibrated_probability_diagnostic",
    }
