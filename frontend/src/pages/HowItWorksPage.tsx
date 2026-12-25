import {
  ArrowDown,
  Braces,
  Database,
  FileCheck2,
  Fingerprint,
  Gauge,
  Link2Off,
  Shield,
} from "lucide-react";

const stages = [
  {
    number: "01",
    title: "SMS input",
    text: "The user submits text only after pressing Analyse. The API validates the request and rejects blank or oversized input.",
    icon: FileCheck2,
  },
  {
    number: "02",
    title: "Validation and privacy processing",
    text: "The backend processes text in memory. Redacted text is used for the historical classifier; original message content is not persisted.",
    icon: Fingerprint,
  },
  {
    number: "03",
    title: "Independent evidence sources",
    text: "Character-level TF-IDF and Logistic Regression classify historical SMS spam. Financial rules match configured text patterns. URL features inspect structure without fetching links.",
    icon: Braces,
  },
  {
    number: "04",
    title: "Hybrid risk assessment",
    text: "The frozen backend policy combines evidence into its risk outcome and heuristic index. The frontend does not calculate or override risk.",
    icon: Gauge,
  },
  {
    number: "05",
    title: "Explainability and recommendations",
    text: "Coefficient contributions explain historical spam log-odds; matched rules and structural URL evidence remain separately visible alongside protective suggestions.",
    icon: Shield,
  },
  {
    number: "06",
    title: "Optional metadata and feedback",
    text: "If configured, derived analysis metadata is stored in PostgreSQL. A short-lived capability permits consent-based structured feedback for human review.",
    icon: Database,
  },
];

export function HowItWorksPage() {
  return (
    <div className="page page-narrow">
      <div className="page-intro">
        <p className="eyebrow">A transparent pipeline</p>
        <h1>How it works</h1>
        <p>Several bounded signals feed the existing backend decision. None independently verifies a sender or confirms fraud.</p>
      </div>
      <section className="pipeline" aria-label="FinGuard AI analysis pipeline">
        {stages.map((stage, index) => {
          const Icon = stage.icon;
          return (
            <div className="pipeline-step-wrap" key={stage.number}>
              <article className="pipeline-step">
                <span className="pipeline-number">{stage.number}</span>
                <span className="pipeline-icon"><Icon size={21} aria-hidden="true" /></span>
                <div><h2>{stage.title}</h2><p>{stage.text}</p></div>
              </article>
              {index < stages.length - 1 && (
                <div className="pipeline-connector" aria-hidden="true"><ArrowDown size={17} /></div>
              )}
            </div>
          );
        })}
      </section>
      <section className="panel explainer-grid">
        <article>
          <h2>Character-level TF-IDF</h2>
          <p>Text is represented with character fragments (3–5 character n-grams) for a Logistic Regression SMS spam classifier. The historical spam score is not a financial-fraud probability.</p>
        </article>
        <article>
          <h2>Financial indicator rules</h2>
          <p>Configuration-driven rules surface patterns such as urgency or requests for sensitive information. A match is evidence to review, not proof of maliciousness.</p>
        </article>
        <article>
          <h2>Offline URL features</h2>
          <p>URL count, scheme and selected structural properties are extracted locally. FinGuard does not resolve, visit or request embedded URLs.</p>
        </article>
        <article>
          <h2>Heuristic risk aggregation</h2>
          <p>The backend’s deterministic policy combines bounded evidence into a risk category and optional index. The index is heuristic—not calibrated as a probability.</p>
        </article>
        <article>
          <h2>Coefficient-based explanation</h2>
          <p>Returned contributions indicate direction and magnitude for historical spam log-odds. Private vocabulary and character fragments are not exposed.</p>
        </article>
        <article>
          <h2>PostgreSQL persistence</h2>
          <p>When enabled, PostgreSQL retains derived analysis metadata under configured policy. Original message text, URLs and feedback capability tokens are not stored.</p>
        </article>
      </section>
      <p className="pipeline-note"><Link2Off size={17} aria-hidden="true" /> No external service is called to inspect or follow a message URL.</p>
    </div>
  );
}
