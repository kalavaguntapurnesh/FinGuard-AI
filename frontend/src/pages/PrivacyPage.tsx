import { CheckCircle2, CircleAlert, Database, EyeOff, LockKeyhole } from "lucide-react";

export function PrivacyPage() {
  return (
    <div className="page page-narrow">
      <div className="page-intro">
        <p className="eyebrow">Privacy and responsible use</p>
        <h1>What this prototype does—and does not—retain</h1>
        <p>FinGuard AI is a local academic prototype. This page describes the current documented behaviour, not a certification or production privacy notice.</p>
      </div>
      <div className="privacy-cards">
        <section className="panel privacy-card">
          <span className="privacy-card-icon"><EyeOff size={20} /></span>
          <h2>Message handling</h2>
          <ul>
            <li>Original SMS text is processed in memory and is not persisted by the analysis service.</li>
            <li>The browser does not write SMS text to localStorage, sessionStorage, IndexedDB or analytics.</li>
            <li>Suspicious URLs are analysed structurally and are never visited, resolved or requested.</li>
            <li>Returned text is rendered as text, not inserted as active HTML.</li>
          </ul>
        </section>
        <section className="panel privacy-card">
          <span className="privacy-card-icon"><Database size={20} /></span>
          <h2>Optional metadata retention</h2>
          <ul>
            <li>When persistence is enabled, derived analysis metadata and model provenance may be stored in PostgreSQL.</li>
            <li>The documented local retention setting is 30 days. The cleanup utility is dry-run by default; deletion requires explicit command-line and configuration enablement.</li>
            <li>The prototype does not persist raw message text, URLs, PINs, OTPs, credentials, free-text feedback or plaintext feedback capabilities.</li>
            <li>Feedback is consent-based and limited to structured categories. A capability token is held only in transient application memory and sent only with feedback.</li>
          </ul>
        </section>
      </div>
      <section className="panel privacy-section">
        <div className="section-icon-heading">
          <span className="section-icon"><LockKeyhole size={19} /></span>
          <div><p className="eyebrow">Limitations</p><h2>Use careful judgement</h2></div>
        </div>
        <ul className="privacy-limitations">
          <li><CircleAlert size={17} />Historical spam model scores are not financial-fraud probabilities.</li>
          <li><CircleAlert size={17} />Low observed risk does not prove a message is safe or legitimate.</li>
          <li><CircleAlert size={17} />Financial fraud ground truth is limited and has not been independently verified.</li>
          <li><CircleAlert size={17} />Synthetic scenario evaluation has authored-label and generalisation limitations.</li>
          <li><CircleAlert size={17} />This prototype does not replace official bank channels, bank fraud services or independent verification.</li>
        </ul>
      </section>
      <div className="approval-callout">
        <CheckCircle2 size={19} aria-hidden="true" />
        <p><strong>Review status:</strong> formal privacy and security approval remains outstanding. No GDPR compliance claim or independent security certification is made.</p>
      </div>
    </div>
  );
}
