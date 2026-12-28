import {
  Activity,
  ArrowUpRight,
  BookOpenText,
  CircleHelp,
  KeyRound,
  FileSearch,
  Home,
  LockKeyhole,
  Menu,
  Shield,
  X,
} from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { useServiceStatus } from "../hooks/useServiceStatus";
import type { ServiceStatus } from "../types/api";

const navigation = [
  { to: "/", label: "Overview", icon: Home, end: true },
  { to: "/analyse", label: "Analyse SMS", icon: FileSearch },
  { to: "/performance", label: "Model results", icon: Activity },
  { to: "/how-it-works", label: "How it works", icon: BookOpenText },
  { to: "/privacy", label: "Privacy", icon: LockKeyhole },
  { to: "/about", label: "About", icon: CircleHelp },
  { to: "/admin", label: "Administrator", icon: KeyRound },
];

function StatusPill({ status }: { status: ServiceStatus }) {
  const readiness = status.readiness?.status;
  const available = status.health?.status === "alive" && readiness !== "not_ready";
  const label =
    readiness === "degraded"
      ? "Service degraded"
      : readiness === "not_ready"
        ? "Service not ready"
        : available
          ? "Local service connected"
          : "Service connection unknown";
  const tone =
    readiness === "degraded"
      ? "status-warning"
      : readiness === "not_ready" || !available
        ? "status-muted"
        : "status-good";
  return (
    <div className={`status-pill ${tone}`} aria-live="polite">
      <span className="status-dot" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

export function Layout() {
  const { status, refresh } = useServiceStatus();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <header className="site-header">
        <div className="site-header-inner flex items-center justify-between">
          <Link to="/" className="brand" aria-label="FinGuard AI home">
            <span className="brand-mark" aria-hidden="true">
              <Shield size={21} strokeWidth={2.2} />
            </span>
            <span className="brand-text">
              <strong>FinGuard AI</strong>
              <span>SMS risk decision support</span>
            </span>
          </Link>
          <div className="header-right">
            <nav className="desktop-nav" aria-label="Main navigation">
              {navigation.map(({ to, label, icon: Icon, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  className={({ isActive }) =>
                    `nav-link${isActive ? " nav-link-active" : ""}`
                  }
                >
                  <Icon size={16} aria-hidden="true" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
            <StatusPill status={status} />
            <button
              type="button"
              className="mobile-menu-toggle"
              aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={menuOpen}
              aria-controls="mobile-navigation"
              onClick={() => setMenuOpen((open) => !open)}
            >
              {menuOpen ? <X size={21} /> : <Menu size={21} />}
            </button>
          </div>
        </div>
        {menuOpen && (
          <nav
            id="mobile-navigation"
            className="mobile-nav"
            aria-label="Mobile navigation"
          >
            {navigation.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `mobile-nav-link${isActive ? " mobile-nav-link-active" : ""}`
                }
                onClick={() => setMenuOpen(false)}
              >
                <Icon size={18} aria-hidden="true" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        )}
      </header>

      <main id="main-content" className="main-content">
        <Outlet context={{ status, refresh }} />
      </main>

      <footer className="site-footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <span className="footer-shield"><Shield size={17} /></span>
            <span>FinGuard AI</span>
          </div>
          <p>
            Academic prototype · Decision support only · Not a bank or fraud
            verification service
          </p>
          <Link to="/privacy" className="footer-link">
            Privacy & limitations <ArrowUpRight size={14} aria-hidden="true" />
          </Link>
        </div>
      </footer>
    </div>
  );
}
