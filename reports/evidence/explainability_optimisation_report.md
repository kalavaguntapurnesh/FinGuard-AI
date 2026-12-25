# Explainability Optimisation Report

The predictor now caches fitted feature names, coefficient vector and classifier intercept. Sparse feature indices and sparse coefficient contributions remain used. The implementation does not iterate over all 50,000 fitted features or create a dense coefficient matrix.

Median explanations are benchmarked with the Phase 4.1 development suite. Numerical reconstruction remains based on the same intercept and sparse TF-IDF feature contributions; no model prediction or threshold was changed.
