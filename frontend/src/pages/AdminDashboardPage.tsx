import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import type {
  AdminOverview,
  CategoryAnalytics,
  PerformanceMetrics,
  RiskAnalytics,
  SystemHealth,
  FeedbackItem,
} from "../types/admin";
import {
  adminLogout,
  getAdminCategories,
  getAdminFeedback,
  getAdminHealth,
  getAdminOverview,
  getAdminPerformance,
  getAdminRisk,
  getAdminToken,
  reviewAdminFeedback,
} from "../services/adminApi";

type TimeRange = "24h" | "7d" | "30d" | "all";

export function AdminDashboardPage() {
  const navigate = useNavigate();
  const [timeRange, setTimeRange] = useState<TimeRange>("24h");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [risk, setRisk] = useState<RiskAnalytics | null>(null);
  const [categories, setCategories] = useState<CategoryAnalytics | null>(null);
  const [performance, setPerformance] = useState<PerformanceMetrics | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [feedback, setFeedback] = useState<FeedbackItem[]>([]);

  const load = useCallback(async () => {
    if (!getAdminToken()) {
      navigate("/admin/login", { replace: true });
      return;
    }
    setLoading(true);
    setError("");
    try {
      const [overviewData, riskData, categoryData, performanceData, healthData, feedbackData] =
        await Promise.all([
          getAdminOverview(timeRange),
          getAdminRisk(timeRange),
          getAdminCategories(timeRange),
          getAdminPerformance(timeRange),
          getAdminHealth(),
          getAdminFeedback("pending", 25),
        ]);
      setOverview(overviewData);
      setRisk(riskData);
      setCategories(categoryData);
      setPerformance(performanceData);
      setHealth(healthData);
      setFeedback(feedbackData.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Dashboard data is unavailable.");
    } finally {
      setLoading(false);
    }
  }, [navigate, timeRange]);

  useEffect(() => {
    void load();
  }, [load]);

  async function logout() {
    try {
      await adminLogout();
    } finally {
      navigate("/admin/login", { replace: true });
    }
  }

  async function review(
    feedbackId: string,
    status: "reviewed" | "dismissed" | "needs_investigation",
  ) {
    const outcome =
      status === "reviewed"
        ? "inconclusive"
        : status === "dismissed"
          ? "dismissed"
          : "needs_investigation";
    try {
      await reviewAdminFeedback(feedbackId, status, outcome);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Review could not be saved.");
    }
  }

  return (
    <div className="admin-dashboard">
      <div className="admin-dashboard-heading">
        <div>
          <p className="eyebrow">Restricted administration</p>
          <h1>Administrator dashboard</h1>
        </div>
        <div className="admin-dashboard-actions">
          <label>
            Time range
            <select
              value={timeRange}
              onChange={(event) => setTimeRange(event.target.value as TimeRange)}
            >
              <option value="24h">Last 24 hours</option>
              <option value="7d">Last 7 days</option>
              <option value="30d">Last 30 days</option>
              <option value="all">All available records</option>
            </select>
          </label>
          <button type="button" className="secondary-button" onClick={() => void load()}>
            Refresh
          </button>
          <button type="button" className="secondary-button" onClick={() => void logout()}>
            Log out
          </button>
        </div>
      </div>

      {loading && <p className="admin-status" role="status">Loading administrator data...</p>}
      {error && <p className="admin-error" role="alert">{error}</p>}

      {overview && (
        <>
          <section className="admin-card-grid" aria-label="Overview metrics">
            <article className="panel admin-stat"><span>Persisted analyses</span><strong>{overview.persisted_analysis_count}</strong></article>
            <article className="panel admin-stat"><span>High-risk assessments</span><strong>{overview.persisted_risk_distribution.high}</strong></article>
            <article className="panel admin-stat"><span>Medium-risk assessments</span><strong>{overview.persisted_risk_distribution.medium}</strong></article>
            <article className="panel admin-stat"><span>Low observed risk</span><strong>{overview.persisted_risk_distribution.low}</strong></article>
            <article className="panel admin-stat"><span>Insufficient evidence</span><strong>{overview.persisted_risk_distribution.insufficient}</strong></article>
            <article className="panel admin-stat"><span>Pending feedback</span><strong>{overview.pending_feedback_count}</strong></article>
            <article className="panel admin-stat"><span>Average processing duration</span><strong>{overview.analysis_latency.average_ms?.toFixed(1) ?? "Unavailable"} ms</strong></article>
            <article className="panel admin-stat"><span>P95 processing duration</span><strong>{overview.analysis_latency.p95_ms?.toFixed(1) ?? "Unavailable"} ms</strong></article>
          </section>

          <section className="panel admin-section" aria-labelledby="risk-analytics-heading">
            <h2 id="risk-analytics-heading">Risk analytics</h2>
            {risk ? (
              <div className="admin-two-column">
                <div>
                  <h3>Observed financial risk distribution</h3>
                  <ul>
                    <li>High: {risk.risk_distribution.high}</li>
                    <li>Medium: {risk.risk_distribution.medium}</li>
                    <li>Low observed: {risk.risk_distribution.low}</li>
                    <li>Insufficient evidence: {risk.risk_distribution.insufficient}</li>
                  </ul>
                  <p className="fine-print">These are assessment counts, not confirmed fraud incidents.</p>
                </div>
                <div>
                  <h3>Historical spam predictions</h3>
                  <ul>
                    <li>Spam: {risk.spam_distribution.spam ?? 0}</li>
                    <li>Ham: {risk.spam_distribution.ham ?? 0}</li>
                  </ul>
                  <p className="fine-print">Spam predictions are not financial-fraud ground truth.</p>
                </div>
              </div>
            ) : <p className="empty-state">Risk analytics unavailable.</p>}
          </section>

          <section className="panel admin-section" aria-labelledby="category-heading">
            <h2 id="category-heading">Threat categories</h2>
            {categories ? (
              <>
                {categories.category_counts.length > 0 ? (
                  <ul className="admin-category-list">
                    {categories.category_counts.map((item) => (
                      <li key={item.category_id}>
                        <span>{item.name}</span><strong>{item.count}</strong>
                      </li>
                    ))}
                  </ul>
                ) : <p className="empty-state">No observed category identifiers are available for this range.</p>}
                <p className="fine-print">
                  {categories.multi_category_note} Historical missing values remain unavailable.
                </p>
              </>
            ) : <p className="empty-state">Category analytics unavailable.</p>}
          </section>

          <section className="panel admin-section" aria-labelledby="performance-heading">
            <h2 id="performance-heading">System performance</h2>
            {performance ? (
              <>
                <dl className="data-grid">
                  <div><dt>Median persisted analysis</dt><dd>{performance.analysis_latency.median_ms?.toFixed(1) ?? "Unavailable"} ms</dd></div>
                  <div><dt>P95 persisted analysis</dt><dd>{performance.analysis_latency.p95_ms?.toFixed(1) ?? "Unavailable"} ms</dd></div>
                  <div><dt>Process-local HTTP error rate</dt><dd>{performance.http_telemetry.error_rate === null ? "Unavailable" : `${(performance.http_telemetry.error_rate * 100).toFixed(2)}%`}</dd></div>
                </dl>
                {performance.alerts.map((alert) => (
                  <p key={alert.code} className="admin-alert">
                    <strong>{alert.severity.toUpperCase()}</strong> · {alert.message}
                  </p>
                ))}
                <p className="fine-print">
                  Persisted processing durations are internal model/service durations, not browser or HTTP latency.
                  HTTP telemetry is process-local and resets on restart.
                </p>
              </>
            ) : <p className="empty-state">Performance metrics unavailable.</p>}
          </section>

          <section className="panel admin-section" aria-labelledby="health-heading">
            <h2 id="health-heading">System health</h2>
            {health ? (
              <ul className="admin-health-list">
                {health.components.map((component) => (
                  <li key={component.name}>
                    <span>{component.name}</span>
                    <strong>{component.status}</strong>
                    <small>{component.detail}</small>
                  </li>
                ))}
              </ul>
            ) : <p className="empty-state">Health state unavailable.</p>}
          </section>

          <section className="panel admin-section" aria-labelledby="feedback-heading">
            <h2 id="feedback-heading">Pending customer feedback</h2>
            {feedback.length > 0 ? (
              <ul className="admin-feedback-list">
                {feedback.map((item) => (
                  <li key={item.feedback_id}>
                    <div>
                      <strong>{item.feedback_type.replaceAll("_", " ")}</strong>
                      <small>{item.perceived_risk ?? "No perceived risk"} · {item.created_at}</small>
                    </div>
                    <div className="admin-feedback-actions">
                      <button type="button" onClick={() => void review(item.feedback_id, "reviewed")}>Mark reviewed</button>
                      <button type="button" onClick={() => void review(item.feedback_id, "dismissed")}>Dismiss</button>
                      <button type="button" onClick={() => void review(item.feedback_id, "needs_investigation")}>Investigate</button>
                    </div>
                  </li>
                ))}
              </ul>
            ) : <p className="empty-state">No pending feedback for the current database state.</p>}
          </section>
        </>
      )}
    </div>
  );
}
