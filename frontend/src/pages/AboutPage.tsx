import { ArrowRight, Database, GitBranch, ShieldCheck, TerminalSquare } from "lucide-react";
import { Link } from "react-router-dom";

export function AboutPage() {
  return (
    <div className="page page-narrow">
      <div className="page-intro">
        <p className="eyebrow">About the project</p>
        <h1>FinGuard AI</h1>
        <p className="about-lede">
          An MSc engineering prototype exploring transparent, reproducible
          decision support for suspicious SMS messages in a financial
          cybersecurity context.
        </p>
      </div>
      <section className="about-objective panel">
        <span className="about-mark"><ShieldCheck size={23} /></span>
        <div>
          <p className="eyebrow">Academic project objective</p>
          <h2>Design, develop and evaluate an explainable SMS financial-risk assessment system.</h2>
          <p>
            The work preserves the original Part 1 SMS classification baseline
            and adds a separate, evidence-linked financial indicator and
            heuristic risk layer. Formal scope approval is unconfirmed; exact
            original Part 1 requirements still need extraction from the
            submitted report.
          </p>
        </div>
      </section>
      <section className="section-block">
        <div className="section-heading">
          <p className="eyebrow">Current implementation</p>
          <h2>A local modular monolith</h2>
        </div>
        <div className="stack-grid">
          <article><TerminalSquare size={19} /><h3>Frontend</h3><p>React, TypeScript, Vite, Tailwind CSS and accessible component-based pages.</p></article>
          <article><GitBranch size={19} /><h3>Analysis</h3><p>Python, FastAPI and scikit-learn with a locked historical SMS classifier and static rule-based indicators.</p></article>
          <article><Database size={19} /><h3>Persistence</h3><p>PostgreSQL, SQLAlchemy and Alembic for derived metadata and structured feedback when enabled.</p></article>
        </div>
      </section>
      <section className="panel about-limitations">
        <h2>Research and data engineering</h2>
        <p>
          The project records dataset provenance, privacy-preserving processing,
          group-aware historical splits, frozen evaluation, DVC data metadata
          and MLflow experiment records. Contemporary prediction counts are
          descriptive because compatible verified labels are unavailable.
        </p>
        <h2>Current limitations and future work</h2>
        <ul>
          <li>No independently verified financial-fraud detection accuracy.</li>
          <li>No administrator authentication, feedback review dashboard or advanced monitoring UI.</li>
          <li>No formal academic/privacy/security approval or production-readiness claim.</li>
          <li>Final system evaluation, deployment evidence and academic submission preparation remain outstanding.</li>
        </ul>
        <div className="about-actions">
          <Link to="/how-it-works" className="text-link">Explore the architecture <ArrowRight size={15} /></Link>
          <Link to="/performance" className="text-link">Review measured results <ArrowRight size={15} /></Link>
        </div>
      </section>
    </div>
  );
}
