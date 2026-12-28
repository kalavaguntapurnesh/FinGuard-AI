export type AdminRole = "administrator" | "reviewer";

export interface AdminLoginResponse {
  access_token: string;
  token_type: "Bearer";
  expires_in_seconds: number;
  username: string;
  role: AdminRole;
}

export interface AdminMe {
  admin_id: string;
  username: string;
  role: AdminRole;
}

export interface RiskDistribution {
  high: number;
  medium: number;
  low: number;
  insufficient: number;
}

export interface LatencyMetrics {
  sample_count: number;
  average_ms: number | null;
  median_ms: number | null;
  p95_ms: number | null;
  max_ms: number | null;
  source: "persisted_analysis_processing_duration";
}

export interface HttpTelemetry {
  scope: "process_local_memory";
  sample_count: number;
  success_count: number;
  failed_count: number;
  status_counts: Record<string, number>;
  average_ms: number | null;
  median_ms: number | null;
  p95_ms: number | null;
  max_ms: number | null;
  error_rate: number | null;
  resets_on_restart: true;
}

export interface AdminOverview {
  time_range: "24h" | "7d" | "30d" | "all";
  window_start: string | null;
  window_end: string;
  persisted_analysis_count: number;
  persisted_risk_distribution: RiskDistribution;
  persisted_feedback_count: number;
  pending_feedback_count: number;
  analysis_latency: LatencyMetrics;
  http_telemetry: HttpTelemetry;
  system_status: "healthy" | "degraded" | "unavailable" | "unknown";
}

export interface RiskAnalytics {
  time_range: "24h" | "7d" | "30d" | "all";
  window_start: string | null;
  window_end: string;
  risk_distribution: RiskDistribution;
  spam_distribution: Record<string, number>;
  volume: Array<{ timestamp: string; all_analyses: number; high_risk: number }>;
}

export interface CategoryAnalytics {
  time_range: "24h" | "7d" | "30d" | "all";
  window_start: string | null;
  window_end: string;
  category_counts: Array<{ category_id: string; name: string; count: number }>;
  no_observed_category_count: number;
  category_data_available: boolean;
  multi_category_note: string;
}

export interface SystemHealth {
  checked_at: string;
  overall_status: "healthy" | "degraded" | "unavailable" | "unknown";
  components: Array<{
    name: string;
    status: "healthy" | "degraded" | "unavailable" | "unknown";
    checked_at: string;
    detail: string;
  }>;
}

export interface PerformanceMetrics {
  time_range: "24h" | "7d" | "30d" | "all";
  window_start: string | null;
  window_end: string;
  analysis_latency: LatencyMetrics;
  http_telemetry: HttpTelemetry;
  alerts: Array<{ severity: "critical" | "warning" | "info"; code: string; message: string }>;
}

export interface FeedbackItem {
  feedback_id: string;
  analysis_id: string;
  created_at: string;
  feedback_type: string;
  perceived_risk: string | null;
  review_status: string;
  reviewed_at: string | null;
  reviewer_id: string | null;
  review_outcome: string | null;
}
