import type {
  AnalysisResponse,
  ErrorResponse,
  FeedbackRequest,
  FeedbackResponse,
  HealthResponse,
  ModelInfoResponse,
  ReadinessResponse,
  RiskInfoResponse,
} from "../types/api";

export const MAX_SMS_LENGTH = 2000;

export function resolveApiBaseURL(value: string | undefined): string | null {
  if (!value) return "http://127.0.0.1:8000";
  let url: URL;
  try {
    url = new URL(value);
  } catch (error) {
    if (error instanceof TypeError) return null;
    throw error;
  }
  const localHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
  if (
    !["http:", "https:"].includes(url.protocol) ||
    !localHosts.has(url.hostname.toLowerCase()) ||
    url.username ||
    url.password ||
    (url.pathname !== "" && url.pathname !== "/") ||
    url.search ||
    url.hash
  ) {
    return null;
  }
  return url.origin;
}

export const API_BASE_URL = resolveApiBaseURL(import.meta.env.VITE_API_BASE_URL);

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type Guard<T> = (value: unknown) => value is T;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isString(value: unknown): value is string {
  return typeof value === "string";
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(isString);
}

function isNumericRecord(value: unknown): value is Record<string, number> {
  return (
    isRecord(value) &&
    Object.values(value).every((item) => isFiniteNumber(item))
  );
}

function isHealth(value: unknown): value is HealthResponse {
  return isRecord(value) && value.status === "alive";
}

function isReadiness(value: unknown): value is ReadinessResponse {
  if (!isRecord(value) || !isRecord(value.components)) return false;
  const { components } = value;
  return (
    ["ready", "degraded", "not_ready"].includes(String(value.status)) &&
    ["available", "unavailable"].includes(String(components.model)) &&
    ["available", "unavailable"].includes(String(components.risk_engine)) &&
    ["available", "unavailable", "disabled"].includes(String(components.database)) &&
    ["available", "unavailable", "disabled"].includes(String(components.persistence))
  );
}

function isModelInfo(value: unknown): value is ModelInfoResponse {
  return (
    isRecord(value) &&
    isString(value.model_identifier) &&
    isString(value.algorithm) &&
    isString(value.feature_extraction) &&
    isFiniteNumber(value.classification_threshold) &&
    isString(value.score_type) &&
    isNumericRecord(value.historical_evaluation) &&
    isString(value.intended_use) &&
    isStringArray(value.known_limitations)
  );
}

function isRiskInfo(value: unknown): value is RiskInfoResponse {
  return (
    isRecord(value) &&
    isString(value.risk_engine_version) &&
    isStringArray(value.supported_risk_levels) &&
    isStringArray(value.evidence_sources) &&
    isString(value.scoring_explanation) &&
    isStringArray(value.limitations)
  );
}

function isAnalysis(value: unknown): value is AnalysisResponse {
  if (!isRecord(value)) return false;
  const spam = value.spam_classification;
  const risk = value.financial_risk;
  const url = value.url_analysis;
  const explanation = value.model_explanation;
  const uncertainty = value.uncertainty;
  const versions = value.versions;
  const riskLevels = [
    "LOW_OBSERVED_RISK",
    "MEDIUM_RISK",
    "HIGH_RISK",
    "INSUFFICIENT_EVIDENCE",
  ];
  const validContributions = (items: unknown) =>
    Array.isArray(items) &&
    items.every(
      (item) =>
        isRecord(item) &&
        ["spam_supporting", "ham_supporting"].includes(String(item.direction)) &&
        isFiniteNumber(item.contribution),
    );
  const validThreatCategories = (categories: unknown) => {
    if (categories === undefined || categories === null) return true;
    if (!isRecord(categories)) return false;
    if (!isString(categories.mapping_version)) return false;
    if (!Array.isArray(categories.observed_categories)) return false;
    const validCategory = (item: unknown) =>
      isRecord(item) &&
      isString(item.id) &&
      isString(item.name) &&
      isString(item.description) &&
      isStringArray(item.supporting_indicator_ids) &&
      isString(item.privacy_safe_explanation) &&
      isStringArray(item.recommendation_ids);
    if (!categories.observed_categories.every(validCategory)) return false;
    return (
      categories.no_observed_category === null ||
      validCategory(categories.no_observed_category)
    );
  };

  return (
    isString(value.request_id) &&
    (value.analysis_id === null || isString(value.analysis_id)) &&
    (value.feedback_capability === null || isString(value.feedback_capability)) &&
    ["stored", "unavailable", "disabled"].includes(
      String(value.persistence_status),
    ) &&
    value.analysis_status === "completed" &&
    value.model_available === true &&
    isRecord(spam) &&
    ["spam", "ham"].includes(String(spam.prediction)) &&
    isFiniteNumber(spam.score) &&
    isString(spam.score_type) &&
    isFiniteNumber(spam.threshold) &&
    isString(spam.calibration) &&
    isString(spam.model_name) &&
    isString(spam.dataset_version) &&
    isRecord(risk) &&
    riskLevels.includes(String(risk.risk_level)) &&
    (risk.risk_index === null || isFiniteNumber(risk.risk_index)) &&
    risk.risk_index_is_probability === false &&
    isString(risk.summary) &&
    isFiniteNumber(risk.text_indicator_points) &&
    isFiniteNumber(risk.url_indicator_points) &&
    isFiniteNumber(risk.spam_support_points) &&
    (risk.combination_points === undefined ||
      isFiniteNumber(risk.combination_points)) &&
    (risk.combination_evidence === undefined ||
      isStringArray(risk.combination_evidence)) &&
    isNumericRecord(risk.text_group_scores) &&
    Array.isArray(risk.url_evidence) &&
    typeof risk.abstained === "boolean" &&
    Array.isArray(value.financial_indicators) &&
    value.financial_indicators.every(
      (item) =>
        isRecord(item) &&
        isString(item.id) &&
        isString(item.category) &&
        isString(item.description) &&
        isFiniteNumber(item.points) &&
        isString(item.source),
    ) &&
    isRecord(url) &&
    isNumericRecord(url.features) &&
    isString(url.interpretation) &&
    isRecord(explanation) &&
    isString(explanation.method) &&
    isString(explanation.interpretation) &&
    isFiniteNumber(explanation.decision_logit) &&
    isFiniteNumber(explanation.reconstructed_decision_logit) &&
    isFiniteNumber(explanation.feature_count) &&
    validContributions(explanation.positive_contributions) &&
    validContributions(explanation.negative_contributions) &&
    Array.isArray(value.recommendations) &&
    value.recommendations.every(
      (item) => isRecord(item) && isString(item.id) && isString(item.text),
    ) &&
    validThreatCategories(value.financial_threat_categories) &&
    isFiniteNumber(value.processing_duration_ms) &&
    isNumericRecord(value.component_duration_ms) &&
    isRecord(uncertainty) &&
    typeof uncertainty.model_score_is_not_fraud_probability === "boolean" &&
    typeof uncertainty.risk_index_is_not_fraud_probability === "boolean" &&
    isString(uncertainty.financial_fraud_ground_truth) &&
    isStringArray(uncertainty.limitations) &&
    isRecord(versions) &&
    isString(versions.model_sha256) &&
    isString(versions.indicator_catalogue) &&
    isString(versions.risk_policy)
  );
}

function isFeedback(value: unknown): value is FeedbackResponse {
  return (
    isRecord(value) &&
    isString(value.feedback_id) &&
    value.status === "received_for_review"
  );
}

function errorFromPayload(payload: unknown, status: number): ApiError {
  if (
    isRecord(payload) &&
    isRecord(payload.error) &&
    isString(payload.error.message) &&
    isString(payload.error.code)
  ) {
    return new ApiError(payload.error.message, status, payload.error.code);
  }
  return new ApiError(
    status >= 500
      ? "The service could not complete the request. Please retry."
      : "The request was rejected. Check the supplied information.",
    status,
    "HTTP_ERROR",
  );
}

async function requestJson<T>(
  path: string,
  guard: Guard<T>,
  options: RequestInit = {},
  acceptedErrorStatuses: number[] = [],
  timeoutMs = 20000,
): Promise<T> {
  if (!API_BASE_URL) {
    throw new ApiError(
      "The configured API endpoint must be a local loopback address. No message was sent.",
      0,
      "INVALID_API_BASE_URL",
    );
  }
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  const externalSignal = options.signal;
  const abortFromCaller = () => controller.abort();
  externalSignal?.addEventListener("abort", abortFromCaller, { once: true });
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok && !acceptedErrorStatuses.includes(response.status)) {
      throw errorFromPayload(payload, response.status);
    }
    if (!guard(payload)) {
      throw new ApiError(
        "The service returned a response that did not match its documented contract.",
        response.status,
        "UNEXPECTED_RESPONSE",
      );
    }
    return payload;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (controller.signal.aborted) {
      if (externalSignal?.aborted) {
        throw new ApiError("This request was cancelled.", 0, "REQUEST_CANCELLED");
      }
      throw new ApiError(
        "The request timed out. The analysis may still finish on the service; retry when ready.",
        0,
        "REQUEST_TIMEOUT",
      );
    }
    if (error instanceof TypeError) {
      throw new ApiError(
        "The FinGuard service is unavailable. Check that the local API is running and retry.",
        0,
        "BACKEND_UNAVAILABLE",
      );
    }
    throw new ApiError(
      "The request could not be completed. Please retry.",
      0,
      "REQUEST_FAILED",
    );
  } finally {
    window.clearTimeout(timer);
    externalSignal?.removeEventListener("abort", abortFromCaller);
  }
}

export function getHealth(signal?: AbortSignal) {
  return requestJson("/health", isHealth, { signal }, [], 6000);
}

export function getReadiness(signal?: AbortSignal) {
  return requestJson("/ready", isReadiness, { signal }, [503], 8000);
}

export function getModelInfo(signal?: AbortSignal) {
  return requestJson("/api/v1/model/info", isModelInfo, { signal }, [], 8000);
}

export function getRiskInfo(signal?: AbortSignal) {
  return requestJson("/api/v1/risk/info", isRiskInfo, { signal }, [], 8000);
}

export function analyseMessage(message: string, signal?: AbortSignal) {
  return requestJson(
    "/api/v1/analyse",
    isAnalysis,
    {
      method: "POST",
      body: JSON.stringify({ message }),
      signal,
    },
    [],
    20000,
  );
}

export function submitFeedback(feedback: FeedbackRequest, signal?: AbortSignal) {
  return requestJson(
    "/api/v1/feedback",
    isFeedback,
    {
      method: "POST",
      body: JSON.stringify(feedback),
      signal,
    },
    [],
    10000,
  );
}

export function isErrorResponse(value: unknown): value is ErrorResponse {
  return (
    isRecord(value) &&
    isRecord(value.error) &&
    isString(value.error.code) &&
    isString(value.error.message) &&
    isString(value.error.request_id)
  );
}
