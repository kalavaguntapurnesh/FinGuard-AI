# Phase 11 Reproducibility Report

## Verified reproducibility

- Pinned Python dependencies installed in a fresh virtual environment.
- Pinned Node dependencies installed from `frontend/package-lock.json`.
- Docker backend/frontend images built successfully from existing Dockerfiles.
- Docker Compose configuration validated.
- Alembic migration lifecycle passed on a separate PostgreSQL test container.
- Historical model lock, metadata and frozen-test checksums are recorded.
- MLflow experiment records are present locally.
- DVC 3.59.0 and `pathspec` 0.12.1 are available and can execute status.

## DVC warning audit

The existing DVC status is not clean:

| Stage | Changed dependency or output |
|---|---|
| `generate_eda` | `reports/tables` output |
| `phase4_development_evaluation` | `ml/fraud_indicators/detector.py`, `ml/risk_engine/risk_engine.py`, `ml/risk_engine/recommendations.py`, `ml/risk_engine/analysis_service.py` |
| `phase4_1_development_validation` | Same four implementation dependencies and `reports/phase4_1` output |

These files changed after the earlier locked stage run or contain implementation evolution that DVC detects. The drift explains why no clean pipeline status is claimed. It does not require or justify overwriting `dvc.lock`.

The frozen Phase 9 evidence is outside the current Phase 4/4.1 DVC stages and remains checksum-verified. No DVC reproduction was run against the deployed model or original results.

## MLflow provenance

Local MLflow storage contains two experiments and 177 runs: 174 historical development runs and 3 locked-evaluation runs. The locked model metadata records seed 42, fixed character TF-IDF configuration, Logistic Regression hyperparameters, threshold 0.5 and package versions.

## Clean-room limitations

Fresh Python and Node installation was verified. A complete optional training rerun was not executed because it is unnecessary for Phase 11, could replace generated evidence and may alter historical artifacts. Any future reproduction must occur in an isolated workspace and must preserve the existing lock and protected evidence.
