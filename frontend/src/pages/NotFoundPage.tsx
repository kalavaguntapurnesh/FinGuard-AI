import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="page page-narrow">
      <div className="empty-page">
        <p className="eyebrow">404 · Page not found</p>
        <h1>This page is not available.</h1>
        <Link to="/" className="button button-primary">Return to overview</Link>
      </div>
    </div>
  );
}
