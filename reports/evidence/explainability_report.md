# Explainability Report

Local model explanations use the fitted Phase 3 character TF-IDF transformer and the Logistic Regression coefficient vector. Feature contributions are transformed TF-IDF values multiplied by learned coefficients. The explanation reports intercept plus positive and negative contributions separately and reconstructs the decision score.

The last focused suite includes a numerical reconstruction test. Character fragments are privacy-filtered and are not presented as standalone causal word evidence.

The explanation represents SMS spam log-odds only. Matched financial rules, static URL features and the hybrid risk decision are reported separately.
