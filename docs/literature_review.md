# Initial Literature Review

Research snapshot: 24 December 2026. This is an initial Phase 2A review, not a systematic review. Nine papers were selected for SMS spam, smishing, URL signals, explanations and reproducibility. Bibliographic metadata were checked for all nine; abstracts were read where accessible. The UCI introductory paper is represented by its metadata and official dataset-page citation because the ACM page was blocked. Full-text availability limits are stated rather than filled with assumed methods. Full citations and access notes are in [references.md](references.md).

## SMS spam and smishing

### Almeida, Hidalgo and Yamakami (2011) — SMS spam collection

The UCI page identifies this paper as the introductory paper for the SMS Spam Collection and describes its research-source composition and single-file class/text format. UCI lists 5,574 instances; the local Phase 2A inspection independently found 5,574 lines and source labels `ham`/`spam`. The ACM page was not accessible, so no additional paper-level experimental claims are made here. This source supports the required historical baseline, not a banking-fraud target.

### Cormack, Gómez Hidalgo and Puertas Sánz (2007) — short-message filtering

The abstract describes SMS as very short text that challenges traditional bag-of-words filters, and compares feature-based with compression-model-based filters across real SMS, blog, and email-summary corpora. It reports that using different features improved filtering, while compression models performed well without that change. This supports evaluating multiple text representations and classical baselines rather than assuming a single model is adequate. The ACM full text was inaccessible, so protocol details and numerical results were not independently reviewed.

### Nahapetyan et al. (2024) — SMS phishing tactics and infrastructure

The abstract describes a multi-year collection from public reporting gateways and analyzes SMS phishing messages, campaigns and infrastructure. It highlights near-identical messages and infrastructure relationships as useful campaign evidence. The repository README says its release includes raw messages and destination numbers, plus campaign URLs and timestamps. The repository's MIT licence does not clearly specify rights in those underlying records; this dataset was therefore not downloaded. Published study counts are not treated as the size of any local release.

### Agarwal et al. (2025) — public user-reported smishing

The abstract describes collection from five public forums, 64.5k image attachments, 28.6k sender IDs, 25.9k URLs, seven scam types and 66 languages. These are paper-level units and are not the same as the locally inspected CSV row count. The repository identifies `final_dataset_output.csv` as a labeled smishing dataset and provides a CC BY 4.0 licence. Local inspection found 33,869 rows; `scam_type` is a source category and does not provide a verified legitimate-banking comparison cohort. Repeated normalized text rows require grouping before any split. The ACM page was inaccessible, so the abstract and artifact documentation bound this summary.

### Mahmood and Hameed (2023) — SMS content and URL inspection

The journal abstract describes combining SMS text classification (SVM, Random Forest, AdaBoost and XGBoost) with URL analysis using Google and VirusTotal. It reports 98.5% accuracy, 96.9% precision, 93.1% detection rate and 95.05% F1 for its proposed method. These are the authors' reported results, not independently reproduced here; dataset composition and evaluation protocol were not fully reviewed. Its URL-service lookups are not equivalent to FinGuard AI's static-only URL analysis and should not be used as directly comparable performance claims.

## Explanations and reproducibility

### Ribeiro, Singh and Guestrin (2016) — LIME

The abstract presents LIME as a technique for explaining an individual classifier prediction through a local interpretable approximation and selecting representative, non-redundant explanations. It discusses text and image examples and reports human-subject and simulated experiments. The method is relevant to local explanation research, but an explanation of a prediction does not establish that the prediction is correct or that a local approximation is globally faithful.

### Rudin (2019) — interpretable models in high-stakes settings

The accessible author preprint argues that post-hoc explanations of black-box models can perpetuate problems in high-stakes decisions and advocates models that are interpretable by design where feasible. This supports considering inherently interpretable models and keeping user-facing explanations bounded. It is an argument and survey of examples, not evidence that an explanation guarantees safety or validity for SMS fraud.

### Barredo Arrieta et al. (2020) — XAI taxonomy and responsible AI

The accessible preprint reviews definitions and taxonomies of explainability, emphasizes the intended audience, and discusses challenges connecting explainability with responsible AI and deployment. This motivates distinguishing a model-level feature contribution from a user-facing scam explanation and documenting the audience and limitations of each. It does not validate any particular FinGuard explanation method.

### Kapoor and Narayanan (2023) — leakage and reproducibility

The published-version abstract surveys 17 fields and reports leakage in 294 papers, classifies eight leakage types, and proposes model information sheets. Its reproducibility study reports that correcting leakage changed conclusions about complex models versus logistic regression. The earlier arXiv preprint abstract reports a different paper count (329); the journal-version figure is used here, and the difference is retained as a version note. This reinforces group-aware partitions, frozen tests, explicit preprocessing boundaries and full experiment reporting.

## Implications and bounded contribution

1. Preserve UCI SMS spam classification as a mandatory Part 1 baseline; prevent duplicate text from crossing partitions.
2. Treat contemporary positive-only smishing data as a distinct generalisation track. Verify label compatibility first and do not infer false-positive rate or overall accuracy without negatives.
3. Keep static URL analysis distinct from studies that query external reputation services; FinGuard must not visit, resolve or upload suspicious URLs.
4. Separate interpretable-model features, local model explanations and user protective guidance. None alone establishes correctness or safety.
5. Freeze tests before tuning, report data/label/source limits, and capture reproducible environment and experiment metadata.

The provisional contribution remains a transparent, reproducible, banking-focused AI cybersecurity prototype with comparative experimental evaluation. This review does not assert novelty, priority, or that FinGuard AI is the first of its kind. Current data do not establish a compatible legitimate-banking cohort, so a binary financial-fraud evaluation is not yet feasible.

