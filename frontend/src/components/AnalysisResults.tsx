import {
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  Clock3,
  Database,
  ExternalLink,
  Info,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";
import type { AnalysisResponse } from "../types/api";
import { FeedbackForm } from "./FeedbackForm";
import { RiskAssessment } from "./RiskAssessment";

const featureLabels: Record<string, string> = {
  url_present: "URL detected",
  url_count: "URL count",
  url_total_length: "Combined URL length",
  url_max_length: "Longest URL length",
  https_url_count: "HTTPS URL count",
  https_scheme_indicator: "HTTPS scheme present",
  ip_host_indicator: "IP-address host indicator",
  punycode_indicator: "Punycode indicator",
  subdomain_count: "Subdomain count",
  unusual_host_indicator: "Unusual host-character indicator",
  userinfo_indicator: "Embedded user-info indicator",
  nonstandard_port_indicator: "Non-standard port indicator",
  malformed_url_indicator: "Malformed URL indicator",
};

function readableKey(value: string) {
  return featureLabels[value] ?? value.replaceAll("_", " ");
}

function ContributionGroup({
  title,
  items,
}: {
  title: string;
  items: AnalysisResponse["model_explanation"]["positive_contributions"];
}) {
  if (items.length === 0) {
    return (
      <div className="contribution-group">
        <h3>{title}</h3>
        <p className="muted-copy">No contributions in this direction were returned.</p>
      </div>
    );
  }
  const max = Math.max(...items.map((item) => Math.abs(item.contribution)), 0.000001);
  return (
    <div className="contribution-group">
      <h3>{title}</h3>
      <ul className="contribution-list">
        {items.map((item, index) => {
          const supportsSpam = item.direction === "spam_supporting";
          const contributionDirection = supportsSpam
            ? "supports historical spam prediction"
            : "opposes historical spam prediction";
          const percent = Math.max(
            2,
            Math.min(100, (Math.abs(item.contribution) / max) * 100),
          );
          return (
            <li key={`${item.direction}-${index}`} className="contribution-row">
              <div className="contribution-copy">
                <span>
                  {supportsSpam ? (
                    <ArrowUpRight size={15} aria-hidden="true" />
                  ) : (
                    <ArrowDownRight size={15} aria-hidden="true" />
                  )}
                  Contribution {index + 1} · {supportsSpam ? "supports spam" : "supports ham"}
                </span>
                <strong>{item.contribution.toFixed(4)}</strong>
              </div>
              <div
                className={`contribution-track ${supportsSpam ? "contribution-spam" : "contribution-ham"}`}
                role="img"
                aria-label={`${contributionDirection}, contribution ${item.contribution.toFixed(4)}`}
              >
                <span style={{ width: `${percent}%` }} />
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export function AnalysisResults({
  analysis,
  onFeedbackSubmitted,
}: {
  analysis: AnalysisResponse;
  onFeedbackSubmitted: () => void;
}) {
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const { spam_classification: spam, financial_risk: risk } = analysis;
  const features = analysis.url_analysis.features;
  const urlCount = features.url_count;
  const scoreDescription =
    spam.score_type.toLowerCase().includes("probability")
      ? "Uncalibrated model score, not a financial-fraud probability"
      : "Model decision score, not a probability";

  return (
    <div className="analysis-results" aria-live="polite">
      <div className="result-heading">
        <div>
          <p className="eyebrow">Analysis completed</p>
          <h2>Your message assessment</h2>
        </div>
        <span className="response-time">
          <Clock3 size={15} aria-hidden="true" />
          {analysis.processing_duration_ms.toFixed(1)} ms
        </span>
      </div>

      <RiskAssessment
        risk={risk}
      />

      <section className="panel result-section" aria-labelledby="spam-heading">
        <div className="section-title-row">
          <div>
            <p className="eyebrow">Historical SMS classifier</p>
            <h2 id="spam-heading">Spam classification</h2>
          </div>
          <span className={`classification-badge ${spam.prediction === "spam" ? "badge-warning" : "badge-neutral"}`}>
            {spam.prediction}
          </span>
        </div>
        <p className="muted-copy">
          This predicts historical SMS spam/ham, not financial fraud. It is one
          evidence source in the separate backend risk decision.
        </p>
        <dl className="data-grid">
          <div><dt>Model score</dt><dd>{spam.score.toFixed(4)}</dd></div>
          <div><dt>Score type</dt><dd>{spam.score_type}</dd></div>
          <div><dt>Classification threshold</dt><dd>{spam.threshold.toFixed(4)}</dd></div>
          <div><dt>Calibration</dt><dd>{spam.calibration}</dd></div>
        </dl>
        <p className="fine-print">{scoreDescription}</p>
      </section>

      <section className="panel result-section" aria-labelledby="indicators-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><ShieldCheck size={19} /></span>
          <div>
            <p className="eyebrow">Transparent rule evidence</p>
            <h2 id="indicators-heading">Financial cybersecurity indicators</h2>
          </div>
        </div>
        {analysis.financial_indicators.length > 0 ? (
          <ul className="evidence-list">
            {analysis.financial_indicators.map((item) => (
              <li key={item.id}>
                <div className="evidence-title">
                  <strong>{item.category}</strong>
                  <span>{item.points > 0 ? `+${item.points}` : item.points} points</span>
                </div>
                <p>{item.description}</p>
                <small>Evidence source: {item.source}</small>
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty-state">No configured financial indicators matched this message.</p>
        )}
        <p className="fine-print">
          Indicators are pattern matches, not proof of malicious intent, sender
          identity or financial loss.
        </p>
      </section>

      <section className="panel result-section" aria-labelledby="threat-categories-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><ShieldCheck size={19} /></span>
          <div>
            <p className="eyebrow">Evidence presentation</p>
            <h2 id="threat-categories-heading">Observed Financial Threat Categories</h2>
          </div>
        </div>
        {analysis.financial_threat_categories ? (
          analysis.financial_threat_categories.observed_categories.length > 0 ? (
            <div className="threat-category-list" role="list">
              {analysis.financial_threat_categories.observed_categories.map((category) => {
                const advice = analysis.recommendations.filter((recommendation) =>
                  category.recommendation_ids.includes(recommendation.id),
                );
                return (
                  <article
                    className="threat-category"
                    role="listitem"
                    key={category.id}
                  >
                    <h3>{category.name}</h3>
                    <p className="muted-copy">{category.description}</p>
                    <p className="fine-print">{category.privacy_safe_explanation}</p>
                    {category.supporting_indicator_ids.length > 0 && (
                      <div>
                        <strong>Supporting detected indicators</strong>
                        <ul className="threat-category-indicators">
                          {category.supporting_indicator_ids.map((indicatorId) => (
                            <li key={indicatorId}>{indicatorId.replaceAll("_", " ")}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {advice.length > 0 && (
                      <div>
                        <strong>Protective advice</strong>
                        <ul className="recommendation-list">
                          {advice.map((recommendation) => (
                            <li key={recommendation.id}>{recommendation.text}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          ) : analysis.financial_threat_categories.no_observed_category ? (
            <div className="empty-state">
              <strong>
                {analysis.financial_threat_categories.no_observed_category.name}
              </strong>
              <p>
                {analysis.financial_threat_categories.no_observed_category.description}
              </p>
              <p className="fine-print">
                {analysis.financial_threat_categories.no_observed_category.privacy_safe_explanation}
              </p>
            </div>
          ) : (
            <p className="muted-copy">No supported threat category was observed.</p>
          )
        ) : risk.risk_level === "INSUFFICIENT_EVIDENCE" ? (
          <p className="muted-copy">
            Insufficient evidence: no supported financial threat category is asserted.
          </p>
        ) : (
          <p className="muted-copy">
            Financial threat categories are not available in this response.
          </p>
        )}
        <p className="fine-print">
          Categories describe observed evidence only. They do not confirm fraud,
          sender identity or transaction authenticity.
        </p>
      </section>

      <section className="panel result-section" aria-labelledby="url-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><ExternalLink size={19} /></span>
          <div>
            <p className="eyebrow">Offline structural inspection</p>
            <h2 id="url-heading">Static URL analysis</h2>
          </div>
        </div>
        <div className="url-count">
          <strong>{typeof urlCount === "number" ? urlCount : "Not reported"}</strong>
          <span>detected URL{urlCount === 1 ? "" : "s"}</span>
        </div>
        <p className="muted-copy">{analysis.url_analysis.interpretation}</p>
        <ul className="feature-grid">
          {Object.entries(features).map(([key, value]) => (
            <li key={key}><span>{readableKey(key)}</span><strong>{value}</strong></li>
          ))}
        </ul>
        <p className="fine-print">
          Links are never opened or made clickable. Structural characteristics
          do not prove a URL is malicious or legitimate. Extraction is
          pattern-based; malformed, obfuscated or otherwise unrecognised URL
          text can be missed. There is no live reputation check or destination
          verification.
        </p>
      </section>

      <section className="panel result-section" aria-labelledby="explanation-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><Info size={19} /></span>
          <div>
            <p className="eyebrow">Actual model outputs</p>
            <h2 id="explanation-heading">Explainable AI</h2>
          </div>
        </div>
        <p className="muted-copy">{analysis.model_explanation.interpretation}</p>
        <div className="explanation-meta">
          <span>{analysis.model_explanation.method}</span>
          <span>{analysis.model_explanation.feature_count} active features</span>
          <span>Decision logit: {analysis.model_explanation.decision_logit.toFixed(4)}</span>
        </div>
        <div className="contribution-columns">
          <ContributionGroup
            title="Supporting historical spam prediction"
            items={analysis.model_explanation.positive_contributions}
          />
          <ContributionGroup
            title="Opposing historical spam prediction"
            items={analysis.model_explanation.negative_contributions}
          />
        </div>
        <p className="fine-print">
          Bars compare the returned contributions within each displayed group;
          values remain the actual backend contributions. Character n-grams can
          be fragments rather than complete words. Contributions concern
          historical SMS-spam log-odds, not financial-fraud probability. Private
          feature vocabulary is intentionally not exposed.
        </p>
      </section>

      <section className="panel result-section" aria-labelledby="recommendations-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><ShieldCheck size={19} /></span>
          <div>
            <p className="eyebrow">Protective guidance</p>
            <h2 id="recommendations-heading">Recommended next steps</h2>
          </div>
        </div>
        {analysis.recommendations.length > 0 ? (
          <ul className="recommendation-list">
            {analysis.recommendations.map((recommendation) => (
              <li key={recommendation.id}>{recommendation.text}</li>
            ))}
          </ul>
        ) : (
          <p className="muted-copy">No recommendations were returned.</p>
        )}
        <p className="fine-print">
          Verify a request through a contact method you independently obtain
          from an official source—not a number or link in the message.
        </p>
      </section>

      <section className="panel result-section system-information" aria-labelledby="system-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><Database size={19} /></span>
          <div>
            <p className="eyebrow">Processing and provenance</p>
            <h2 id="system-heading">System information</h2>
          </div>
        </div>
        <dl className="data-grid">
          <div><dt>Model version</dt><dd>{analysis.spam_classification.model_name} · {analysis.spam_classification.dataset_version}</dd></div>
          <div><dt>Risk configuration</dt><dd>{risk.policy_version}</dd></div>
          <div><dt>Indicator catalogue</dt><dd>{analysis.versions.indicator_catalogue}</dd></div>
          <div><dt>Persistence</dt><dd>{analysis.persistence_status}</dd></div>
        </dl>
        <p className="fine-print">
          {analysis.persistence_status === "stored"
            ? "Derived analysis metadata was stored under the configured local retention policy. The original SMS and URLs are not persisted."
            : analysis.persistence_status === "unavailable"
              ? "Optional metadata persistence was unavailable; the analysis completed without stored feedback capability."
              : "Persistence is disabled; this analysis was not stored."}
        </p>
        <div className="uncertainty-box">
          <strong>Important limitations</strong>
          <p>Financial-fraud ground truth: {analysis.uncertainty.financial_fraud_ground_truth}.</p>
          <ul>
            {analysis.uncertainty.limitations.map((limitation) => (
              <li key={limitation}>{limitation}</li>
            ))}
          </ul>
        </div>
      </section>

      {feedbackSubmitted && (
        <p className="feedback-success" role="status">
          <CheckCircle2 size={18} aria-hidden="true" />
          Structured feedback was received for human review. It is not treated
          as verified fraud ground truth.
        </p>
      )}
      {!feedbackSubmitted &&
        analysis.persistence_status === "stored" &&
        analysis.analysis_id &&
        analysis.feedback_capability && (
          <FeedbackForm
            analysis={analysis}
            onSubmitted={() => {
              setFeedbackSubmitted(true);
              onFeedbackSubmitted();
            }}
          />
        )}
    </div>
  );
}
