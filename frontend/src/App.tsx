import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AboutPage } from "./pages/AboutPage";
import { AnalysePage } from "./pages/AnalysePage";
import { HomePage } from "./pages/HomePage";
import { HowItWorksPage } from "./pages/HowItWorksPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { PerformancePage } from "./pages/PerformancePage";
import { PrivacyPage } from "./pages/PrivacyPage";
import { AdminLoginPage } from "./pages/AdminLoginPage";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { getAdminToken } from "./services/adminApi";
import { useEffect, useState } from "react";

function ProtectedAdminRoute() {
  const [authenticated, setAuthenticated] = useState(() => Boolean(getAdminToken()));
  useEffect(() => {
    const update = () => setAuthenticated(Boolean(getAdminToken()));
    window.addEventListener("finguard-admin-auth", update);
    update();
    return () => window.removeEventListener("finguard-admin-auth", update);
  }, []);
  return authenticated ? <AdminDashboardPage /> : <AdminLoginPage />;
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="analyse" element={<AnalysePage />} />
          <Route path="performance" element={<PerformancePage />} />
          <Route path="how-it-works" element={<HowItWorksPage />} />
          <Route path="privacy" element={<PrivacyPage />} />
          <Route path="about" element={<AboutPage />} />
          <Route path="admin/login" element={<AdminLoginPage />} />
          <Route path="admin" element={<ProtectedAdminRoute />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
