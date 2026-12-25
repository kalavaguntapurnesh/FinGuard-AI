import { AlertTriangle, BarChart3, CircleHelp, FlaskConical } from "lucide-react";
import { useApplicationStatus } from "../hooks/useApplicationStatus";

const comparison = [
  { model: "Multinomial Naive Bayes", feature: "Character TF-IDF", f1: 97.78 },
  { model: "Linear SVM", feature: "Character TF-IDF", f1: 97.78 },
  { model: "Logistic Regression", feature: "Character TF-IDF", f1: 98.36 },
];

const historicalMetrics = [
  { label: "Accuracy", value: "98.83%" },
  { label: "Spam precision", value: "98.82%" },
  { label: "Spam recall", value: "91.30%" },
  { label: "Spam F1-score", value: "94.92%" },
  { label: "ROC-AUC", value: "0.9932" },
  { label: "False-positive rate", value: "≈0.15%" },
];

function HistoricalComparison() {
  return (
    <figure className="chart-figure">
      <figcaption>
        <span className="eyebrow">Validation comparison</span>
        <h3>Best recorded spam F1 by classifier</h3>
        <p>Among the recorded word, character and combined TF-IDF configurations. Values are from the Phase 3 validation table.</p>
      </figcaption>
      <div className="bar-chart" role="img" aria-label="Validation spam F1 comparison: Multinomial Naive Bayes with character TF-IDF 97.78 percent; Linear SVM with character TF-IDF 97.78 percent; Logistic Regression with character TF-IDF 98.36 percent.">
        {comparison.map((item) => (
          <div className="bar-row" key={item.model}>
            <div className="bar-label"><strong>{item.model}</strong><span>{item.feature}</span></div>
            <div className="bar-track"><span style={{ width: `${item.f1}%` }} /></div>
            <strong className="bar-value">{item.f1.toFixed(2)}%</strong>
          </div>
        ))}
      </div>
      <p className="fine-print">Same validation split; selected configurations were later assessed separately on the frozen historical test set. This comparison concerns SMS spam classification only.</p>
    </figure>
  );
}

export function PerformancePage() {
  const { status } = useApplicationStatus();
  return (
    <div className="page page-narrow">
      <div className="page-intro">
        <p className="eyebrow">Measured evidence, clearly scoped</p>
        <h1>Model performance</h1>
        <p>Historical spam metrics, contemporary prediction counts and authored development agreement are separate evidence types.</p>
      </div>

      <div className="warning-callout">
        <AlertTriangle size={19} aria-hidden="true" />
        <p><strong>Not financial-fraud accuracy.</strong> The 98.83% historical accuracy measures SMS spam/ham classification on a frozen UCI test set. No verified financial-fraud performance claim is made.</p>
      </div>

      <section className="panel result-section" aria-labelledby="historical-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><BarChart3 size={19} /></span>
          <div>
            <p className="eyebrow">Track A · historical SMS classification</p>
            <h2 id="historical-heading">Frozen UCI test results</h2>
          </div>
        </div>
        <p className="muted-copy">
          Test size: <strong>767 historical SMS records</strong>. The locked
          Logistic Regression classifier uses character-level TF-IDF. The
          historical test contains 675 ham and 92 spam records.
        </p>
        <div className="metric-grid">
          {historicalMetrics.map((metric) => (
            <div className="metric-card" key={metric.label}>
              <span>{metric.label}</span><strong>{metric.value}</strong>
            </div>
          ))}
        </div>
        <div className="confusion-matrix-wrap">
          <h3>Confusion matrix <span>(actual rows × predicted columns)</span></h3>
          <table className="data-table confusion-matrix">
            <caption className="visually-hidden">Frozen UCI test confusion matrix</caption>
            <thead><tr><th scope="col">Actual / predicted</th><th scope="col">Ham</th><th scope="col">Spam</th></tr></thead>
            <tbody>
              <tr><th scope="row">Ham</th><td>674 true negatives</td><td>1 false positive</td></tr>
              <tr><th scope="row">Spam</th><td>8 false negatives</td><td>84 true positives</td></tr>
            </tbody>
          </table>
        </div>
        <HistoricalComparison />
        <p className="fine-print">
          Source: <code>reports/phase3/evaluation/phase3_locked_test_metrics.csv</code>,
          <code> reports/phase3/training/phase3_validation_results.csv</code>.
          Values are rounded for display.
        </p>
        {status.model ? (
          <div className="runtime-info">
            <strong>Current API model metadata</strong>
            <p>
              {status.model.model_identifier} · {status.model.algorithm} ·{" "}
              {status.model.feature_extraction}
            </p>
            <p>
              Runtime threshold: {status.model.classification_threshold} ·
              score type: {status.model.score_type}
            </p>
            <p>{status.model.intended_use}</p>
          </div>
        ) : (
          <p className="fine-print" role="status">
            Current model metadata is unavailable from the API; the frozen
            research evidence above remains separately identified.
          </p>
        )}
      </section>

      <section className="panel result-section" aria-labelledby="risk-policy-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><CircleHelp size={19} /></span>
          <div><p className="eyebrow">Current backend configuration</p><h2 id="risk-policy-heading">Risk policy information</h2></div>
        </div>
        {status.risk ? (
          <>
            <p className="muted-copy"><strong>{status.risk.risk_engine_version}</strong> · {status.risk.scoring_explanation}</p>
            <ul className="recommendation-list">
              {status.risk.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}
            </ul>
          </>
        ) : (
          <p className="muted-copy" role="status">Current risk policy information is unavailable from the API.</p>
        )}
      </section>

      <section className="panel result-section" aria-labelledby="contemporary-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><CircleHelp size={19} /></span>
          <div>
            <p className="eyebrow">Track B · descriptive only</p>
            <h2 id="contemporary-heading">Contemporary prediction behaviour</h2>
          </div>
        </div>
        <p className="muted-copy">
          The source labels are not independently confirmed as compatible
          fraud/legitimate ground truth. These are prediction counts only—not
          accuracy, recall, precision or financial-fraud metrics.
        </p>
        <div className="cohort-grid">
          <article className="cohort-card">
            <h3>English IMC25 cohort</h3>
            <strong>11,163</strong><span>records</span>
            <dl><div><dt>Predicted spam</dt><dd>5,243</dd></div><div><dt>Predicted ham</dt><dd>5,920</dd></div></dl>
          </article>
          <article className="cohort-card">
            <h3>English banking subset</h3>
            <strong>3,916</strong><span>records · subset of English cohort</span>
            <dl><div><dt>Predicted spam</dt><dd>1,756</dd></div><div><dt>Predicted ham</dt><dd>2,160</dd></div></dl>
          </article>
        </div>
        <p className="fine-print">No false-positive rate or overall accuracy can be inferred from these positive-only/label-incompatible cohorts.</p>
      </section>

      <section className="panel result-section" aria-labelledby="hybrid-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><FlaskConical size={19} /></span>
          <div>
            <p className="eyebrow">Track C · authored synthetic development checks</p>
            <h2 id="hybrid-heading">Hybrid risk agreement</h2>
          </div>
        </div>
        <p className="muted-copy">
          These comparisons use author-written expectations, not verified
          real-world fraud labels. They are engineering checks, not empirical
          fraud accuracy.
        </p>
        <div className="agreement-list">
          <div><span>Original development hybrid</span><strong>21 / 60 · 35%</strong></div>
          <div><span>Supplementary benign challenge set</span><strong>18 / 20 · 90%</strong></div>
          <div><span>Rules-only development agreement</span><strong>23 / 60</strong></div>
          <div><span>Hybrid without static URL features</span><strong>23 / 60</strong></div>
          <div><span>Complete hybrid with static URL features</span><strong>21 / 60</strong></div>
        </div>
        <div className="negative-finding">
          <strong>Negative ablation finding</strong>
          <p>
            On the original authored development set, the complete hybrid’s
            exact agreement (21/60) was lower than the hybrid without URL
            features (23/60). Static URL features did not improve this
            agreement measure in that experiment.
          </p>
        </div>
        <p className="fine-print">
          The supplementary set is a distinct benign/ambiguous challenge set.
          Synthetic expected outcomes are not real-world ground truth; no
          held-out synthetic evaluation is shown here.
        </p>
      </section>
    </div>
  );
}
