import type {
  AdminLoginResponse,
  AdminMe,
  AdminOverview,
  CategoryAnalytics,
  FeedbackItem,
  PerformanceMetrics,
  RiskAnalytics,
  SystemHealth,
} from "../types/admin";
import { API_BASE_URL, ApiError } from "./api";

let accessToken: string | null = null;

export function setAdminToken(token: string | null) {
  accessToken = token;
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("finguard-admin-auth"));
  }
}

export function getAdminToken() {
  return accessToken;
}

async function adminRequest<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  if (!API_BASE_URL) {
    throw new ApiError("The local API endpoint is unavailable.", 0, "INVALID_API_BASE_URL");
  }
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      ...headers,
      ...(init.headers as Record<string, string> | undefined),
    },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const message =
      payload &&
      typeof payload === "object" &&
      "error" in payload &&
      payload.error &&
      typeof payload.error === "object" &&
      "message" in payload.error
        ? String(payload.error.message)
        : "The administrator request could not be completed.";
    if (response.status === 401) setAdminToken(null);
    throw new ApiError(message, response.status, "ADMIN_REQUEST_FAILED");
  }
  return payload as T;
}

export function adminLogin(username: string, password: string) {
  return adminRequest<AdminLoginResponse>(
    "/api/v1/admin/auth/login",
    { method: "POST", body: JSON.stringify({ username, password }) },
  );
}

export function adminMe() {
  return adminRequest<AdminMe>("/api/v1/admin/auth/me");
}

export async function adminLogout() {
  await adminRequest<{ logged_out: true }>("/api/v1/admin/auth/logout", {
    method: "POST",
  });
  setAdminToken(null);
}

export function getAdminOverview(timeRange: string) {
  return adminRequest<AdminOverview>(
    `/api/v1/admin/overview?time_range=${encodeURIComponent(timeRange)}`,
  );
}

export function getAdminRisk(timeRange: string) {
  return adminRequest<RiskAnalytics>(
    `/api/v1/admin/risk-analytics?time_range=${encodeURIComponent(timeRange)}`,
  );
}

export function getAdminCategories(timeRange: string) {
  return adminRequest<CategoryAnalytics>(
    `/api/v1/admin/categories?time_range=${encodeURIComponent(timeRange)}`,
  );
}

export function getAdminPerformance(timeRange: string) {
  return adminRequest<PerformanceMetrics>(
    `/api/v1/admin/performance?time_range=${encodeURIComponent(timeRange)}`,
  );
}

export function getAdminHealth() {
  return adminRequest<SystemHealth>("/api/v1/admin/system-health");
}

export function getAdminFeedback(status = "pending", limit = 25) {
  return adminRequest<{ items: FeedbackItem[]; next_cursor: string | null }>(
    `/api/v1/admin/feedback?status=${encodeURIComponent(status)}&limit=${limit}`,
  );
}

export function reviewAdminFeedback(
  feedbackId: string,
  reviewStatus: "reviewed" | "dismissed" | "needs_investigation",
  reviewOutcome: "accepted" | "rejected" | "inconclusive" | "dismissed" | "needs_investigation",
) {
  return adminRequest<FeedbackItem>(
    `/api/v1/admin/feedback/${encodeURIComponent(feedbackId)}`,
    {
      method: "PATCH",
      body: JSON.stringify({
        review_status: reviewStatus,
        review_outcome: reviewOutcome,
      }),
    },
  );
}
