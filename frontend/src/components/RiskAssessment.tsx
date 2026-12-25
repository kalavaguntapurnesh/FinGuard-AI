import { AlertTriangle, CircleHelp, ShieldCheck, ShieldAlert } from "lucide-react";
import type { FinancialRisk, RiskLevel } from "../types/api";

const riskPresentation: Record<
  RiskLevel,
  { label: string; explanation: string; className: string; Icon: typeof ShieldCheck }
> = {
  LOW_OBSERVED_RISK: {
    label: "Low observed risk",
    explanation:
      "Few configured risk indicators were observed. This does not verify the sender or establish that the message is safe.",
    className: "risk-low",
    Icon: ShieldCheck,
  },
  MEDIUM_RISK: {
    label: "Medium risk",
    explanation:
      "Some indicators warrant caution. Verify independently before responding or taking action.",
    className: "risk-medium",
    Icon: AlertTriangle,
  },
  HIGH_RISK: {
    label: "High risk",
    explanation:
      "Multiple strong indicators warrant caution. Do not use contact details or links in the message to verify it.",
    className: "risk-high",
    Icon: ShieldAlert,
  },
  INSUFFICIENT_EVIDENCE: {
    label: "Insufficient evidence",
    explanation:
      "The available evidence is not enough to make a risk assessment. Treat the result as unknown.",
    className: "risk-unknown",
    Icon: CircleHelp,
  },
};

export function RiskAssessment({
  risk,
}: {
  risk: FinancialRisk;
}) {
  const { risk_level: level, risk_index: riskIndex, summary, abstained } = risk;
  const presentation = riskPresentation[level];
  const Icon = presentation.Icon;
  const hasIndex = typeof riskIndex === "number" && Number.isFinite(riskIndex);
  const width = hasIndex ? `${Math.min(100, Math.max(0, riskIndex))}%` : undefined;

  return (
    <section
      className={`risk-assessment ${presentation.className}`}
      aria-labelledby="risk-heading"
    >
      <div className="risk-assessment-top">
        <span className="risk-icon" aria-hidden="true"><Icon size={24} /></span>
        <div>
          <p className="eyebrow">Backend risk decision</p>
          <h2 id="risk-heading">{presentation.label}</h2>
        </div>
        {abstained && <span className="abstention-label">Abstained</span>}
      </div>
      <p className="risk-summary">{summary}</p>
      <p className="risk-interpretation">{presentation.explanation}</p>
      {hasIndex ? (
        <div className="risk-scale">
          <div className="risk-scale-label">
            <span>Heuristic risk index</span>
            <strong>{riskIndex}/100</strong>
          </div>
          <div
            className="risk-scale-track"
            role="img"
            aria-label={`Heuristic risk index ${riskIndex} out of 100; not a fraud probability`}
          >
            <span className="risk-scale-fill" style={{ width }} />
          </div>
          <p className="fine-print">
            A rule-based score, not a probability of fraud. The backend risk
            category is shown above without frontend recalculation.
          </p>
        </div>
      ) : (
        <p className="fine-print">No heuristic index was returned for this assessment.</p>
      )}
      <dl className="risk-evidence-grid">
        <div><dt>Financial text indicators</dt><dd>{risk.text_indicator_points} points</dd></div>
        <div><dt>Static URL evidence</dt><dd>{risk.url_indicator_points} points</dd></div>
        <div><dt>Historical spam support</dt><dd>{risk.spam_support_points} points</dd></div>
      </dl>
    </section>
  );
}
