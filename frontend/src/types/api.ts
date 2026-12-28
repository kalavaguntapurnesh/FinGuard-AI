export type RiskLevel =
  | "LOW_OBSERVED_RISK"
  | "MEDIUM_RISK"
  | "HIGH_RISK"
  | "INSUFFICIENT_EVIDENCE";

export type FeedbackCategory =
  | "suspected_scam"
  | "believed_legitimate"
  | "unsure"
  | "incorrect_risk_assessment"
  | "explanation_unclear"
  | "recommendation_not_helpful";

export interface ErrorResponse {
  error: {
    code: string;
    message: string;
    request_id: string;
  };
}

export interface HealthResponse {
  status: "alive";
}

export interface ReadinessResponse {
  status: "ready" | "degraded" | "not_ready";
  components: {
    model: "available" | "unavailable";
    risk_engine: "available" | "unavailable";
    database: "available" | "unavailable" | "disabled";
    persistence: "available" | "unavailable" | "disabled";
  };
}

export interface ModelInfoResponse {
  model_identifier: string;
  algorithm: string;
  feature_extraction: string;
  classification_threshold: number;
  score_type: string;
  historical_evaluation: Record<string, number>;
  intended_use: string;
  known_limitations: string[];
}

export interface RiskInfoResponse {
  risk_engine_version: string;
  supported_risk_levels: string[];
  evidence_sources: string[];
  scoring_explanation: string;
  limitations: string[];
}

export interface SpamClassification {
  prediction: "spam" | "ham";
  score: number;
  score_type: string;
  threshold: number;
  calibration: string;
  model_name: string;
  dataset_version: string;
}

export interface IndicatorEvidence {
  id: string;
  category: string;
  description: string;
  points: number;
  source: string;
}

export interface FinancialRisk {
  policy_version: string;
  risk_level: RiskLevel;
  risk_index: number | null;
  risk_index_is_probability: false;
  summary: string;
  text_indicator_points: number;
  url_indicator_points: number;
  spam_support_points: number;
  combination_points?: number;
  combination_evidence?: string[];
  text_group_scores: Record<string, number>;
  url_evidence: Array<Record<string, unknown>>;
  abstained: boolean;
}

export interface UrlAnalysis {
  features: Record<string, number>;
  interpretation: string;
}

export interface FeatureContribution {
  direction: "spam_supporting" | "ham_supporting";
  contribution: number;
}

export interface ModelExplanation {
  method: string;
  interpretation: string;
  decision_logit: number;
  reconstructed_decision_logit: number;
  feature_count: number;
  positive_contributions: FeatureContribution[];
  negative_contributions: FeatureContribution[];
}

export interface Recommendation {
  id: string;
  text: string;
}

export interface FinancialThreatCategory {
  id: string;
  name: string;
  description: string;
  supporting_indicator_ids: string[];
  privacy_safe_explanation: string;
  recommendation_ids: string[];
}

export interface FinancialThreatCategories {
  mapping_version: string;
  observed_categories: FinancialThreatCategory[];
  no_observed_category: FinancialThreatCategory | null;
}

export interface Uncertainty {
  model_score_is_not_fraud_probability: boolean;
  risk_index_is_not_fraud_probability: boolean;
  financial_fraud_ground_truth: string;
  limitations: string[];
}

export interface AnalysisResponse {
  request_id: string;
  analysis_id: string | null;
  feedback_capability: string | null;
  persistence_status: "stored" | "unavailable" | "disabled";
  analysis_status: "completed";
  model_available: true;
  spam_classification: SpamClassification;
  financial_risk: FinancialRisk;
  financial_indicators: IndicatorEvidence[];
  url_analysis: UrlAnalysis;
  model_explanation: ModelExplanation;
  recommendations: Recommendation[];
  financial_threat_categories?: FinancialThreatCategories | null;
  processing_duration_ms: number;
  component_duration_ms: Record<string, number>;
  uncertainty: Uncertainty;
  versions: {
    model_sha256: string;
    indicator_catalogue: string;
    risk_policy: string;
  };
}

export interface FeedbackRequest {
  analysis_id: string;
  capability_token: string;
  feedback_type: FeedbackCategory;
  perceived_risk: RiskLevel | null;
  consent: true;
}

export interface FeedbackResponse {
  feedback_id: string;
  status: "received_for_review";
}

export interface ServiceStatus {
  health: HealthResponse | null;
  readiness: ReadinessResponse | null;
  model: ModelInfoResponse | null;
  risk: RiskInfoResponse | null;
  checkedAt: Date | null;
  error: string | null;
}
