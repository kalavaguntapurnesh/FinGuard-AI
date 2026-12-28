import type {
  AnalysisResponse,
  HealthResponse,
  ModelInfoResponse,
  ReadinessResponse,
  RiskInfoResponse,
} from "../types/api";

export const healthFixture: HealthResponse = { status: "alive" };

export const readinessFixture: ReadinessResponse = {
  status: "ready",
  components: {
    model: "available",
    risk_engine: "available",
    database: "available",
    persistence: "available",
  },
};

export const modelInfoFixture: ModelInfoResponse = {
  model_identifier: "fictional-test-model",
  algorithm: "Logistic Regression",
  feature_extraction: "Character-level TF-IDF",
  classification_threshold: 0.5,
  score_type: "uncalibrated_probability",
  historical_evaluation: { records: 767, accuracy: 0.9883 },
  intended_use: "Test fixture only.",
  known_limitations: ["Fixture, not a production model."],
};

export const riskInfoFixture: RiskInfoResponse = {
  risk_engine_version: "fixture-risk-policy",
  supported_risk_levels: [
    "LOW_OBSERVED_RISK",
    "MEDIUM_RISK",
    "HIGH_RISK",
    "INSUFFICIENT_EVIDENCE",
  ],
  evidence_sources: ["fixture"],
  scoring_explanation: "Fixture scoring information.",
  limitations: ["Fixture only."],
};

export function analysisFixture(
  riskLevel: AnalysisResponse["financial_risk"]["risk_level"] = "HIGH_RISK",
): AnalysisResponse {
  return {
    request_id: "request-fixture",
    analysis_id: "00000000-0000-4000-8000-000000000001",
    feedback_capability: "fixture_capability_only_not_a_secret_value_123456",
    persistence_status: "stored",
    analysis_status: "completed",
    model_available: true,
    spam_classification: {
      prediction: "spam",
      score: 0.91,
      score_type: "uncalibrated_probability",
      threshold: 0.5,
      calibration: "uncalibrated",
      model_name: "fixture-model",
      dataset_version: "fixture-data",
    },
    financial_risk: {
      policy_version: "fixture-policy",
      risk_level: riskLevel,
      risk_index: riskLevel === "INSUFFICIENT_EVIDENCE" ? null : 77,
      risk_index_is_probability: false,
      summary: "Fixture rationale: independent verification is recommended.",
      text_indicator_points: 15,
      url_indicator_points: 10,
      spam_support_points: 3,
      combination_points: 0,
      combination_evidence: [],
      text_group_scores: { urgency: 10 },
      url_evidence: [],
      abstained: riskLevel === "INSUFFICIENT_EVIDENCE",
    },
    financial_threat_categories: {
      mapping_version: "fixture-threat-categories",
      observed_categories: [
        {
          id: "SUSPICIOUS_TRANSACTION_ALERT",
          name: "Suspicious transaction alert indicators",
          description: "A fixture transaction alert is coupled with action pressure.",
          supporting_indicator_ids: ["fixture-indicator"],
          privacy_safe_explanation:
            "Transaction wording is a contextual indicator, not proof of fraud.",
          recommendation_ids: ["verify_official"],
        },
      ],
      no_observed_category: null,
    },
    financial_indicators: [
      {
        id: "fixture-indicator",
        category: "Fictional urgency",
        description: "A fictional test rule matched.",
        points: 15,
        source: "test fixture",
      },
    ],
    url_analysis: {
      features: {
        url_present: 1,
        url_count: 1,
        url_total_length: 25,
        url_max_length: 25,
        https_url_count: 1,
        https_scheme_indicator: 1,
        ip_host_indicator: 0,
        punycode_indicator: 0,
        subdomain_count: 1,
        unusual_host_indicator: 0,
        userinfo_indicator: 0,
        nonstandard_port_indicator: 0,
        malformed_url_indicator: 0,
      },
      interpretation: "Fictional static URL fixture.",
    },
    model_explanation: {
      method: "logistic_regression_coefficients",
      interpretation: "Historical SMS-spam log-odds only.",
      decision_logit: 2.4,
      reconstructed_decision_logit: 2.4,
      feature_count: 3,
      positive_contributions: [
        { direction: "spam_supporting", contribution: 1.25 },
      ],
      negative_contributions: [
        { direction: "ham_supporting", contribution: -0.3 },
      ],
    },
    recommendations: [
      { id: "verify_official", text: "Verify using an independently obtained official channel." },
    ],
    processing_duration_ms: 6.3,
    component_duration_ms: {
      model_prediction_ms: 2.1,
      financial_rule_ms: 1.3,
      static_url_ms: 0.2,
      model_explanation_ms: 2.7,
    },
    uncertainty: {
      model_score_is_not_fraud_probability: true,
      risk_index_is_not_fraud_probability: true,
      financial_fraud_ground_truth: "unverified",
      limitations: ["Fictional fixture only."],
    },
    versions: {
      model_sha256: "fixture-hash",
      indicator_catalogue: "fixture-indicators",
      risk_policy: "fixture-policy",
    },
  };
}
