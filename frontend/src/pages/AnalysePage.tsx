import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Eraser,
  Info,
  LoaderCircle,
  LockKeyhole,
  RotateCw,
} from "lucide-react";
import { useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { AnalysisResults } from "../components/AnalysisResults";
import { useApplicationStatus } from "../hooks/useApplicationStatus";
import { ApiError, analyseMessage, MAX_SMS_LENGTH } from "../services/api";
import type { AnalysisResponse } from "../types/api";

const examples = [
  {
    label: "Suspicious account notice",
    text: "Fictional Example Bank: Your account needs review today. Visit https://account-check.example.com/review to keep access.",
  },
  {
    label: "Transaction notification",
    text: "Example Credit Union: A card purchase was declined. If you do not recognise it, contact us using the number on your card.",
  },
  {
    label: "OTP warning",
    text: "Example Bank security: Never share a one-time code with anyone, even if they claim to be our staff.",
  },
];

function codePointLength(value: string) {
  return Array.from(value).length;
}

function publicError(error: unknown) {
  if (!(error instanceof ApiError)) {
    return "The analysis could not be completed. Please retry.";
  }
  if (error.code === "REQUEST_CANCELLED") return null;
  if (error.code === "MODEL_UNAVAILABLE" || error.code === "ANALYSIS_UNAVAILABLE") {
    return "The analysis model or risk service is unavailable. No result was generated.";
  }
  if (error.code === "MESSAGE_TOO_LONG" || error.status === 413) {
    return `This message exceeds the backend limit of ${MAX_SMS_LENGTH} characters. No text was truncated.`;
  }
  if (error.status === 422 || error.status === 400) {
    return "The backend rejected this request as invalid. Check the message and try again.";
  }
  if (error.code === "REQUEST_TIMEOUT") return error.message;
  if (error.status === 503) {
    return "The analysis service is temporarily unavailable or busy. No substitute result was generated; please retry shortly.";
  }
  return error.message;
}

export function AnalysePage() {
  const { status, refresh } = useApplicationStatus();
  const [message, setMessage] = useState("");
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const activeRequest = useRef<AbortController | null>(null);
  const form = useRef<HTMLFormElement>(null);
  const length = codePointLength(message);
  const tooLong = length > MAX_SMS_LENGTH;
  const unavailable =
    status.readiness?.status === "not_ready" ||
    status.readiness?.components.model === "unavailable" ||
    status.readiness?.components.risk_engine === "unavailable";

  function updateMessage(value: string) {
    activeRequest.current?.abort();
    activeRequest.current = null;
    setLoading(false);
    setMessage(value);
    setAnalysis(null);
    setError(null);
  }

  function clearForm() {
    activeRequest.current?.abort();
    activeRequest.current = null;
    setMessage("");
    setAnalysis(null);
    setError(null);
    setLoading(false);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (activeRequest.current || loading) return;
    if (!message.trim()) {
      setError("Enter a message containing at least one non-whitespace character.");
      setAnalysis(null);
      return;
    }
    if (tooLong) {
      setError(`The backend accepts up to ${MAX_SMS_LENGTH} characters. Your text has not been truncated.`);
      setAnalysis(null);
      return;
    }
    if (unavailable) {
      setError("The model or a required service component is unavailable. No analysis was sent.");
      setAnalysis(null);
      return;
    }

    const controller = new AbortController();
    activeRequest.current = controller;
    setAnalysis(null);
    setError(null);
    setLoading(true);
    try {
      const result = await analyseMessage(message, controller.signal);
      if (!controller.signal.aborted) setAnalysis(result);
    } catch (caught) {
      if (!controller.signal.aborted) setError(publicError(caught));
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        setLoading(false);
      }
    }
  }

  const readiness = status.readiness;
  const serviceLabel = !status.health
    ? "Connection not confirmed"
    : readiness?.status === "ready"
      ? "Analysis and optional persistence ready"
      : readiness?.status === "degraded"
        ? "Analysis available; persistence may be degraded"
        : readiness?.status === "not_ready"
          ? "Required analysis component unavailable"
          : "Checking API readiness";

  return (
    <div className="page page-narrow">
      <div className="page-intro">
        <p className="eyebrow">Private, local analysis</p>
        <h1>Analyse an SMS</h1>
        <p>
          Paste a suspicious message to inspect historical SMS-spam,
          financial-indicator and offline URL evidence. The message is sent only
          to the configured FinGuard API.
        </p>
      </div>

      <div className={`service-inline ${unavailable ? "service-inline-error" : ""}`} aria-live="polite">
        {unavailable ? <AlertCircle size={17} /> : <CheckCircle2 size={17} />}
        <span>{serviceLabel}</span>
        <button type="button" className="text-button" onClick={refresh} aria-label="Refresh service availability">
          <RotateCw size={15} /> Refresh
        </button>
      </div>

      <section className="panel analysis-form-panel">
        <form ref={form} onSubmit={handleSubmit} noValidate>
          <div className="field-heading">
            <label className="field-label" htmlFor="sms-message">Message text</label>
            <span className={`character-count${tooLong ? " character-count-error" : ""}`}>
              {length.toLocaleString()} / {MAX_SMS_LENGTH}
            </span>
          </div>
          <textarea
            id="sms-message"
            name="message"
            value={message}
            onChange={(event) => updateMessage(event.target.value)}
            rows={8}
            placeholder="Paste a message here. Nothing is analysed until you select Analyse message."
            aria-describedby="message-help message-privacy"
            aria-invalid={tooLong}
            onKeyDown={(event: KeyboardEvent<HTMLTextAreaElement>) => {
              if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                event.preventDefault();
                form.current?.requestSubmit();
              }
            }}
          />
          <div className="input-hints">
            <p id="message-help">
              Maximum {MAX_SMS_LENGTH} Unicode characters, matching the backend
              request contract. Text is not silently truncated.
            </p>
            <p>Tip: use Ctrl+Enter (or Cmd+Enter) to analyse.</p>
          </div>
          <div className="form-actions">
            <button
              className="button button-primary"
              type="submit"
              disabled={loading || !message.trim() || tooLong || unavailable}
            >
              {loading ? (
                <><LoaderCircle className="spin" size={17} aria-hidden="true" /> Analysing…</>
              ) : (
                <>Analyse message <ArrowRight size={17} aria-hidden="true" /></>
              )}
            </button>
            <button className="button button-tertiary" type="button" onClick={clearForm} disabled={!message && !analysis && !error}>
              <Eraser size={16} aria-hidden="true" /> Clear
            </button>
          </div>
        </form>
        <div className="privacy-note" id="message-privacy">
          <LockKeyhole size={16} aria-hidden="true" />
          <p>
            The original message is processed in memory and is not stored in
            browser storage, analytics or application logs. When persistence is
            enabled, only derived metadata is retained by the backend.
          </p>
        </div>
      </section>

      <section className="example-section" aria-labelledby="example-heading">
        <div className="section-icon-heading">
          <span className="section-icon"><Info size={18} /></span>
          <div>
            <h2 id="example-heading">Try a fictional example</h2>
            <p className="muted-copy">Examples only fill the input; they are not submitted automatically.</p>
          </div>
        </div>
        <div className="example-buttons">
          {examples.map((example) => (
            <button
              type="button"
              key={example.label}
              className="example-button"
              onClick={() => updateMessage(example.text)}
            >
              {example.label}
            </button>
          ))}
        </div>
      </section>

      {error && (
        <div className="alert-box" role="alert">
          <AlertCircle size={18} aria-hidden="true" />
          <p>{error}</p>
          <button type="button" className="text-button" onClick={() => setError(null)}>Dismiss</button>
        </div>
      )}
      {loading && (
        <p className="visually-hidden" role="status">Analysis is in progress.</p>
      )}
      {analysis && (
        <AnalysisResults
          analysis={analysis}
          onFeedbackSubmitted={() => {
            setAnalysis((current) =>
              current ? { ...current, feedback_capability: null } : current,
            );
          }}
        />
      )}
    </div>
  );
}
