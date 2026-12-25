import { MessageSquareText } from "lucide-react";
import { useState, type FormEvent } from "react";
import { ApiError, submitFeedback } from "../services/api";
import type {
  AnalysisResponse,
  FeedbackCategory,
  RiskLevel,
} from "../types/api";

const feedbackOptions: Array<{ value: FeedbackCategory; label: string }> = [
  { value: "suspected_scam", label: "I suspect this message is a scam" },
  { value: "believed_legitimate", label: "I believe the message is legitimate" },
  { value: "unsure", label: "I am unsure" },
  { value: "incorrect_risk_assessment", label: "The risk assessment seems incorrect" },
  { value: "explanation_unclear", label: "The explanation was unclear" },
  { value: "recommendation_not_helpful", label: "The recommendations were not helpful" },
];

const riskOptions: Array<{ value: RiskLevel; label: string }> = [
  { value: "LOW_OBSERVED_RISK", label: "Low observed risk" },
  { value: "MEDIUM_RISK", label: "Medium risk" },
  { value: "HIGH_RISK", label: "High risk" },
  { value: "INSUFFICIENT_EVIDENCE", label: "Insufficient evidence" },
];

export function FeedbackForm({
  analysis,
  onSubmitted,
}: {
  analysis: AnalysisResponse;
  onSubmitted: () => void;
}) {
  const [category, setCategory] = useState<FeedbackCategory>("unsure");
  const [perceivedRisk, setPerceivedRisk] = useState<RiskLevel | "">("");
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canSubmit =
    analysis.persistence_status === "stored" &&
    Boolean(analysis.analysis_id) &&
    Boolean(analysis.feedback_capability);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit || !analysis.analysis_id || !analysis.feedback_capability || !consent || submitting) {
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const result = await submitFeedback({
        analysis_id: analysis.analysis_id,
        capability_token: analysis.feedback_capability,
        feedback_type: category,
        perceived_risk: perceivedRisk || null,
        consent: true,
      });
      if (result.status === "received_for_review") {
        onSubmitted();
      }
    } catch (caught) {
      const apiError = caught instanceof ApiError ? caught : null;
      setError(
        apiError?.code === "DUPLICATE_FEEDBACK"
          ? "Feedback has already been submitted for this analysis."
          : apiError?.code === "EXPIRED_FEEDBACK_CAPABILITY" ||
              apiError?.code === "INVALID_FEEDBACK_CAPABILITY"
            ? "This feedback session has expired or is invalid. Run a new analysis to submit feedback."
            : apiError?.code === "FEEDBACK_UNAVAILABLE" ||
                apiError?.status === 503
              ? "Feedback storage is unavailable. Your analysis remains available; please try feedback again later."
              : apiError?.message ?? "Feedback could not be submitted. Please retry.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (!canSubmit) return null;

  return (
    <section className="panel feedback-panel" aria-labelledby="feedback-heading">
      <div className="section-icon-heading">
        <span className="section-icon"><MessageSquareText size={19} /></span>
        <div>
          <p className="eyebrow">Optional · structured</p>
          <h2 id="feedback-heading">Share feedback for review</h2>
        </div>
      </div>
      <p className="muted-copy">
        Feedback contains only your selected categories and consent. It is not
        automatically treated as verified fraud ground truth or used to retrain
        the model.
      </p>
      <form className="feedback-form" onSubmit={handleSubmit}>
          <label className="field-label" htmlFor="feedback-category">
            What best describes your feedback?
          </label>
          <select
            id="feedback-category"
            value={category}
            onChange={(event) => {
              const selected = feedbackOptions.find(
                (option) => option.value === event.target.value,
              );
              if (selected) setCategory(selected.value);
            }}
          >
            {feedbackOptions.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
          <label className="field-label" htmlFor="perceived-risk">
            Your perceived risk (optional)
          </label>
          <select
            id="perceived-risk"
            value={perceivedRisk}
            onChange={(event) => {
              const selected = riskOptions.find(
                (option) => option.value === event.target.value,
              );
              setPerceivedRisk(selected?.value ?? "");
            }}
          >
            <option value="">Not provided</option>
            {riskOptions.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
          <label className="consent-row">
            <input
              type="checkbox"
              checked={consent}
              onChange={(event) => setConsent(event.target.checked)}
              required
            />
            <span>
              I consent to submitting this structured feedback for human review.
            </span>
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button button-secondary" type="submit" disabled={!consent || submitting}>
            {submitting ? "Submitting…" : "Submit feedback"}
          </button>
      </form>
    </section>
  );
}
