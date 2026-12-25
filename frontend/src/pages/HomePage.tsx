import {
  ArrowRight,
  Check,
  LockKeyhole,
  ScanSearch,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useApplicationStatus } from "../hooks/useApplicationStatus";

export function HomePage() {
  const { status, refresh } = useApplicationStatus();
  const ready = status.readiness?.status;
  const serviceMessage =
    ready === "ready"
      ? "The local analysis API is ready."
      : ready === "degraded"
        ? "Analysis may be available, but optional database persistence is degraded."
        : ready === "not_ready"
          ? "The model or a required component is unavailable. Analysis is disabled until it recovers."
          : "Connects only to the configured local FinGuard API.";

  return (
    <div className="page page-home">
      <section className="hero">
        <div className="hero-copy">
          <span className="hero-kicker"><Sparkles size={15} /> Academic AI cybersecurity prototype</span>
          <h1>Pause. Check.<br /><span>Then decide.</span></h1>
          <p className="hero-lede">
            Explore the signals in a suspicious SMS with a transparent,
            privacy-minimised research prototype. It combines historical SMS
            spam classification, financial-risk indicators and offline URL
            structure—without opening links.
          </p>
          <div className="hero-actions">
            <Link to="/analyse" className="button button-primary">
              Analyse a message <ArrowRight size={17} aria-hidden="true" />
            </Link>
            <Link to="/how-it-works" className="button button-ghost">
              See how it works
            </Link>
          </div>
          <p className="hero-caveat">
            Decision support only. No real-time bank protection, verified fraud
            detection or guaranteed message safety.
          </p>
        </div>
        <div className="hero-visual" aria-label="FinGuard analysis stages">
          <div className="visual-orbit orbit-one" aria-hidden="true" />
          <div className="visual-orbit orbit-two" aria-hidden="true" />
          <div className="visual-center">
            <span className="visual-shield"><ScanSearch size={29} /></span>
            <span>Evidence-led<br />assessment</span>
          </div>
          <div className="visual-chip chip-a"><span className="chip-dot chip-teal" />SMS classifier</div>
          <div className="visual-chip chip-b"><span className="chip-dot chip-blue" />Financial indicators</div>
          <div className="visual-chip chip-c"><span className="chip-dot chip-amber" />Offline URL structure</div>
          <div className="visual-caption">Backend risk decision · not a fraud probability</div>
        </div>
      </section>

      <section className="service-banner" aria-live="polite">
        <div className="service-banner-icon"><LockKeyhole size={18} /></div>
        <div>
          <strong>Local service status</strong>
          <p>{serviceMessage}</p>
        </div>
        <button type="button" className="text-button" onClick={refresh}>Check again</button>
      </section>

      <section className="section-block">
        <div className="section-heading">
          <p className="eyebrow">Designed for careful review</p>
          <h2>More context. Fewer assumptions.</h2>
          <p>Each signal stays separate so you can see what the prototype observed—and what it cannot establish.</p>
        </div>
        <div className="feature-cards">
          <article className="feature-card">
            <span className="feature-card-icon icon-teal"><ScanSearch size={21} /></span>
            <h3>Inspect the evidence</h3>
            <p>See matched financial indicators, static URL structure and the model’s historical spam score independently.</p>
          </article>
          <article className="feature-card">
            <span className="feature-card-icon icon-blue"><ShieldAlert size={21} /></span>
            <h3>Understand uncertainty</h3>
            <p>Risk decisions come from the backend. A low observed risk is not proof that a message is legitimate.</p>
          </article>
          <article className="feature-card">
            <span className="feature-card-icon icon-pearl"><Check size={21} /></span>
            <h3>Keep it private</h3>
            <p>Messages are analysed in memory and are not persisted. Optional feedback contains bounded categories, not free text.</p>
          </article>
        </div>
      </section>

      <section className="research-callout">
        <div>
          <p className="eyebrow">Research, not a security guarantee</p>
          <h2>See the measurements in context.</h2>
          <p>Historical SMS classification results are not financial-fraud accuracy. Explore the experiment summary and limitations.</p>
        </div>
        <Link to="/performance" className="button button-secondary">
          View model results <ArrowRight size={16} />
        </Link>
      </section>
    </div>
  );
}
