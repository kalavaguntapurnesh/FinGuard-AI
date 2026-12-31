# Evaluation Plan

## Experimental tracks

The original Part 1 SMS classification baseline is a mandatory core component. Experiments in different tracks have distinct targets and must not be conflated.

### Track A — Historical SMS classification

- Dataset: UCI SMS Spam Collection, after Phase 2 provenance, licence and label verification.
- Models: Multinomial Naive Bayes, Linear SVM and Logistic Regression.
- Representations: word-level and character-level TF-IDF.
- Validation: three-fold stratified group-aware cross-validation within the training partition, followed by validation-only comparison and threshold selection. Any learned preprocessing is fitted inside training-fold pipelines only.
- Compare accuracy, precision, recall, F1, false-positive rate, confusion matrix, PR-AUC and ROC-AUC where compatible and appropriate. Report class support and split construction.
- The frozen Phase 2C partitions contain 3,577 training records (3,152 ham / 425 spam), 766 validation records (674 / 92), and 767 test records (675 / 92). Exact/near duplicate components remain group-isolated; the frozen test checksum is `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84`.
- Compare word, character and combined TF-IDF representations with each of the three classifiers. `redacted_text` alone is the model input. Keep all transformations within each training-fold pipeline.
- Report a fixed majority-prior dummy classifier as a reference. Compare the nine primary configurations by the prespecified validation-only ordering, lock one primary configuration and threshold, and evaluate only that locked model on the test set.
- Use group bootstrap confidence intervals for frozen-test metrics. Report model training and in-process inference timing separately from API/service-level latency.

### Track B — Contemporary generalisation

- Evaluate the frozen historical classifier against independently verified contemporary datasets.
- Verify collection dates, provenance, usage permissions and label compatibility before computing metrics.
- Where contemporary data has compatible positive and negative labels, report metrics supported by the label distribution.
- Where only positive phishing examples exist, report appropriate positive-class detection measures (for example recall/detection rate), false negatives and sample counts. Do **not** calculate false-positive rate or overall accuracy from positive-only data. Precision is not estimable without representative negative examples.
- Report domain, temporal and source limitations. Do not tune on the contemporary test set.
- The locally inspected IMC25 artifact has 33,869 rows and a source `scam_type` field; its README describes it as a labeled smishing dataset. The field includes banking and other scam categories but no verified legitimate/negative cohort. Before scoring, establish whether all eligible records have compatible positive phishing labels; if so, report positive-class detection metrics only. Do not infer false-positive rate, accuracy, precision, or binary financial-fraud validity from this source alone.
- The 2024 SMS Phishing Dataset is not acquired; no local evaluation claim may use it until rights/privacy review and label inspection are complete.

### Track C — Financial fraud risk assessment

Compare, if sufficient compatible financial-fraud labels exist:

1. ML-only financial-fraud baseline.
2. Rule-only financial-fraud assessment.
3. Hybrid ML-plus-rule assessment.
4. Hybrid assessment with static URL features.
5. Hybrid assessment without static URL features (ablation).

Use the identical eligible evaluation records and compatible ground-truth labels for direct comparisons. Record exclusions and missing evidence. If labels are insufficient, do not fabricate results; narrow claims to validated SMS classification and financial-risk indicator testing.

Current Phase 2A finding: the available data do not establish both legitimate banking and financial-fraud labels on the same eligible records. The ML-only, rule-only, hybrid, and URL ablation comparisons are therefore **not yet evaluable**. The IMC25 `banking` category is a smishing subtype label, not a compatible negative/control cohort. FinGuard-500 has no records. One hundred authored synthetic scenarios exist for engineering checks, but they are not compatible empirical ground truth and must not be reported as real-world fraud results.

## Risk outcome mapping and abstention

For a pre-registered binary financial-fraud evaluation, map **Medium** and **High** to a positive/caution outcome, **Low observed risk** to a negative model outcome, and **Insufficient evidence** to abstention. This mapping is an evaluation convention, not a safety guarantee. Report three-/four-outcome distributions separately where data supports them.

For abstaining systems, report abstention rate and coverage (`non-abstained eligible records / all eligible records`), plus errors and appropriate metrics among non-abstained predictions. Also report total eligible records and abstained records. Never hide abstentions by excluding them without disclosure.

## Threshold selection and test freezing

- Create group-aware validation and test partitions before tuning; freeze the test data and record its manifest/hash.
- Select model, risk and abstention thresholds using validation data only.
- Do not adjust thresholds after observing test outcomes.
- Keep campaign/source grouping and duplicate controls across partitions.
- Direct comparisons require the same eligible records and compatible target labels.

## Metrics

Classification metrics include accuracy, precision, recall, F1-score, false-positive rate, confusion matrix, PR-AUC and ROC-AUC where appropriate. Calibration is reported only when probabilities are technically justified and empirically validated.

## Phase 2B set status

- The UCI frozen train, validation and test CSVs are created with the fixed seed 42 and group-aware duplicate controls.
- No TF-IDF representation, classifier, threshold or model performance result is created in Phase 2B.
- The English IMC25 and English banking cohorts remain external and positive-only until label compatibility is approved.
- The 100 authored synthetic scenarios are separate development and held-out test cases split by template family; neither partition is used for Phase 3 training, tuning or empirical model-performance claims.

## Phase 2C corrected set status

- Unified exact/near connected components control UCI split isolation.
- English and English-banking IMC25 cohorts are deduplicated and category-conflict records are quarantined.
- Exact and near cross-dataset overlap is recomputed explicitly.
- Synthetic development and held-out records are separated by disjoint template families.
- Structural URL indicators are prepared without URL network access; TF-IDF input remains redacted text.

## Phase 3 model evaluation status

- The training stage is restricted to the train and validation CSVs; it validates their SHA-256 values and row counts from `configs/phase3_ml.yaml`.
- `StratifiedGroupKFold` folds are checked for group isolation and both target classes. TF-IDF is fitted within each pipeline fold, never on validation or test.
- Validation selects hyperparameters/configuration and the operating threshold. The selected model artifact, checksum, parameters, threshold, and validation rationale are written to `models/phase3/locked_experiment.json` before the test evaluator loads the frozen test CSV.
- Naive Bayes and Logistic Regression scores are uncalibrated classifier outputs. Linear SVM uses a decision score, not a probability. Reliability plots, Brier score and log loss are reported only for probability-producing classifiers, with explicit uncalibrated status.
- Contemporary IMC25 evaluation is limited to descriptive prediction counts and score distributions because source-label compatibility has not been independently confirmed. It is not used for training, feature selection, threshold selection or model selection.
- Synthetic held-out scenarios are not used to train or tune Phase 3 models and are not reported as empirical fraud ground truth.

## Phase 4 development boundary

- Development and held-out synthetic partitions contain 60/40 scenarios with disjoint template families.
- Phase 4 uses only the development partition for rule and threshold design.
- Held-out scenario messages and expectations are reserved for Phase 9; they have not been inspected or evaluated in Phase 4.
- Development ablation components are ML-only mapping, rules-only assessment, hybrid without URL features and complete hybrid assessment.
- Risk outputs use a justified mapping to the authored risk categories and are not real-world fraud accuracy.
- The Phase 3 model, artifact, threshold and frozen test remain unchanged.
- Benign false-escalation metrics are unavailable because the development partition has no low-risk/authored-benign cases.

## Phase 5 API smoke evaluation

- Backend unit and integration tests, including one integration path using the locked local model.
- Execute a separate set of eight fictional HTTP API requests, saving response-only examples as functional demonstrations, not evaluation cases or fraud ground truth.
- Measure a preliminary real-loopback HTTP workload at 1, 5 and 10 sequential clients with 20 requests per client at each level. Report cold start, warm single-request latency, median/P95/P99, throughput, errors, hardware/software and process CPU/RSS. CPU/RSS include the local benchmark client and server in one process.
- This 320-request smoke workload is distinct from the NFR-001 10-client × 20-request Phase 9 acceptance workload. It is not a scalability claim; P99 estimates from these small samples are unstable.

## Phase 6 persistence and feedback evaluation

- PostgreSQL migration lifecycle: run `scripts/verify_postgres_migrations.py` only with a separate loopback `*_test` database; verify upgrade to head, downgrade to base, re-upgrade, expected tables/keys/constraints, absence of raw-content columns and final revision.
- PostgreSQL integration tests exercise schema/provenance, derived-only analysis persistence, digest-only 15-minute capability handling, valid/invalid/expired/duplicate/concurrent feedback, consent/schema validation, transaction rollback, application-level audit guards, concurrent analysis writes, database outage and retention dry-run/apply behavior.
- Exercise the actual model/API against fictional demonstration messages in local PostgreSQL. Save sanitized response-only evidence; never persist SMS examples, URLs or plaintext capabilities in evidence.
- Compare local request timings with persistence disabled and enabled using 20 measured requests per mode, one warm-up per mode, one sequential client and fictional short messages. Report P50/P95/P99, status counts, process CPU/RSS, software/hardware, PostgreSQL version and exact measurement boundary.
- This benchmark uses in-process FastAPI `TestClient` caller wall time, including test-client overhead and (when enabled) the database round trip. It excludes network transport and cold start. It is a small persistence-overhead diagnostic, not the NFR-001 200-request acceptance workload, a capacity claim, or an ML evaluation.
- User feedback remains unverified until human review and is not used as fraud ground truth, classification accuracy, model selection, threshold tuning or training.
- Phase 6 uses the already locked classifier only for inference in API tests/demonstrations; no training, TF-IDF fitting or threshold tuning is part of this phase.

## System evaluation

- Unit and integration testing
- End-to-end testing
- Input validation and obfuscation robustness
- Concurrent workload and P95 latency
- CPU and memory usage
- Failure handling and recovery
- Reproducibility and pinned dependency checks

## Provisional system acceptance targets and workload

- Spam classification: an acceptance threshold is to be set from the validated baseline and/or peer convention during Phase 3.
- P95 analysis latency: <=500 ms for the documented workload, excluding cold start and external network/client latency.
- Provisional workload: 10 concurrent clients, each issuing 20 sequential requests (200 total), on a documented test machine, after one warm-up run; report request mix, software versions, hardware, duration, throughput, median/P95/P99 latency, errors, CPU and peak memory. This is a target workload to validate and refine, not a claimed capacity result.
- Zero policy violations in URL safety tests: no visited, resolved or executed suspicious URLs.
- Reproducibility: the same frozen evaluation result after rerunning under pinned environment and seed conditions.
- Fault recovery: safe documented handling of injected failures.

Measure latency from API request receipt to response completion within the service boundary; separately report client-observed latency if measured. Record CPU model/core count, RAM, OS, container limits, and database/model placement. Keep warm-up and cold-start measurements separate. These targets are provisional and require empirical justification. Phase 3 reports only an in-process model benchmark, not this API workload or service-level target.

The Phase 5 configured request budget is a soft synchronous-analysis budget, checked after inference completes. If exceeded, the result is discarded and the API returns a controlled 503; the active CPU work is not preempted. Phase 9 must separately assess cancellation/resource limits, end-to-end latency and the full acceptance workload.

## Phase 7 frontend integration boundary

- Frontend unit/component tests use mocked HTTP responses; they are not end-to-end or model-evaluation evidence. They validate navigation, request gating, input limits, backend result rendering, all four backend risk categories, null risk indices, safe text rendering, explanation directions, feedback consent/capability handling, duplicate-submission prevention, errors and absence of browser-storage writes.
- Local end-to-end checks use the actual running React/Vite application, FastAPI service, locked model/risk configuration and PostgreSQL development database, with fictional messages only. API values are compared to the displayed risk and spam outputs. These are functional integration demonstrations, not a representative accuracy sample or a service-capacity test.
- The frontend does not calculate risk categories, tune thresholds, compute additional ML metrics, follow URLs, persist input, or change the model/risk/test artifacts. Cancellable browser requests do not guarantee cancellation of synchronous backend CPU work.
- Responsive/accessibility checks include keyboard navigation, semantic labels/statuses, reduced-motion styling, chart summaries and representative viewport overflow checks. They are not a complete independent WCAG 2.2 AA audit.
- Phase 7 neither trains the classifier nor fits TF-IDF. It does not open or evaluate any of the 40 held-out synthetic scenarios. Administrator workflows remain deferred to Phase 8; system acceptance/load testing and comparative experimental evaluation remain in Phase 9.

## Phase 7.2 development refinement boundary

- Load only the 60 original development scenarios and 20 supplementary authored challenges.
- Preserve the original 40-scenario held-out partition and never expose reserved message text or expectations.
- Compare original and candidate risk configurations on identical development records.
- Use ML-only, rules-only, hybrid-without-URL and complete-hybrid mappings with identical definitions.
- Report exact agreement, four-level confusion matrices, high-risk under-escalation, low-risk over-escalation, abstention and coverage.
- Select a candidate only for development evidence. Do not tune against held-out or external data.
- The historical model, 0.5 threshold, TF-IDF fitting, UCI partitions and frozen test remain outside Phase 7.2.
- Development findings are not real-world fraud accuracy or a production acceptance result.

## Phase 7.3 category presentation boundary

- Derive categories only from existing matched indicator IDs and existing recommendations.
- Do not add detection rules, scores, thresholds or category probabilities.
- Use 60 original and 20 supplementary development scenarios plus component fixtures only.
- Verify single/multi/no-category behavior, legitimate context, determinism and API/UI compatibility.
- Report category distributions and mapping consistency without claiming category classification accuracy.
- Preserve Phase 7.2 risk agreement and hold-out boundaries.

## Phase 10.1 Docker scalability boundary

- Benchmark only the running Docker deployment with controlled synthetic development fixtures.
- Preserve the frozen model, 0.5 threshold, Phase 7.2 risk/indicator configurations, Phase 7.3 category mapping and Phase 9 results.
- Test 1, 5, 10, 25 and 50 concurrent clients only if the stop conditions permit; use 20 requests per client, 20 warm-up requests, 3 repetitions and a 5-second HTTP timeout.
- Keep request composition identical across concurrency levels and report actual status distribution, throughput, HTTP P50/P95/P99, internal processing duration and browser/HTTP boundaries.
- Persist only derived metadata; clearly label all benchmark operational records as synthetic test data and do not remove the named PostgreSQL volume.
- Record Docker/host resources and stop if error rate reaches 20%, sustained capacity failure occurs or container CPU reaches the predeclared 90% threshold.
- Report P95 against the original 1-second target only as contextual evidence. Docker-on-Windows is not the original Colab CPU environment.

## Phase 9 held-out and system evaluation boundary

- Freeze the protocol, metrics and approach definitions before reading held-out text or outcomes.
- Evaluate exactly the 40 reserved synthetic scenarios and report the actual expected-risk distribution.
- Reuse locked Track A historical results and Track B descriptive contemporary outputs.
- Compare ML-only, rules-only, hybrid-without-URL, original hybrid and refined hybrid approaches.
- Report exact agreement, confusion matrices, under/over-escalation, abstention and paired differences.
- Treat insufficient evidence as abstention, not an ordinal risk level.
- Report category observations descriptively where independent category labels are unavailable.
- Preserve model, thresholds, configurations and held-out expectations after evaluation.

## Phase 10.2 failure and security boundary

- Use reversible, controlled local failures; do not delete database volumes or reset the live database.
- Test database interruption with the existing deployment only when it can be restored safely; distinguish liveness, readiness and persistence availability.
- Exercise required persistence in an isolated instance rather than changing the main deployment policy.
- Exercise invalid model startup in an isolated instance and never modify or replace the frozen model artifact.
- Stop and recreate only the affected backend/frontend container during service-interruption tests and verify the next successful request.
- Use controlled fictional fixtures, temporary validation accounts and revoked sessions for security tests.
- Report failure condition, expected and actual behavior, detection/recovery times, data integrity and PASS/FAIL/NOT_VERIFIED status.
- Do not claim production security certification or use unavailable separate test databases for destructive live-database operations.

## Verification and validation

Verification asks whether components meet specifications. Validation asks whether stakeholder tasks are appropriate and usable. Human-participant work requires institutional ethics approval. Scenario-based validation may be used if approved participant access is unavailable, with the limitation disclosed.

