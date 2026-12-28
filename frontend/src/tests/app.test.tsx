import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { RiskAssessment } from "../components/RiskAssessment";
import { ApiError, analyseMessage, resolveApiBaseURL } from "../services/api";
import {
  analysisFixture,
  healthFixture,
  modelInfoFixture,
  readinessFixture,
  riskInfoFixture,
} from "./fixtures";
import type { AnalysisResponse } from "../types/api";

function jsonResponse(payload: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  } as Response);
}

function setupApi(
  options: {
    readiness?: typeof readinessFixture;
    analysis?: AnalysisResponse;
    analysisStatus?: number;
    analysisError?: unknown;
    feedbackError?: unknown;
    pendingAnalysis?: Promise<Response>;
  } = {},
) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/health")) return jsonResponse(healthFixture);
    if (url.endsWith("/ready")) {
      const body = options.readiness ?? readinessFixture;
      return jsonResponse(body, body.status === "not_ready" ? 503 : 200);
    }
    if (url.endsWith("/api/v1/model/info")) return jsonResponse(modelInfoFixture);
    if (url.endsWith("/api/v1/risk/info")) return jsonResponse(riskInfoFixture);
    if (url.endsWith("/api/v1/analyse")) {
      if (init?.method !== "POST") return jsonResponse({}, 405);
      if (options.pendingAnalysis) return options.pendingAnalysis;
      if (options.analysisError) {
        return jsonResponse(options.analysisError, options.analysisStatus ?? 503);
      }
      return jsonResponse(options.analysis ?? analysisFixture());
    }
    if (url.endsWith("/api/v1/feedback")) {
      if (options.feedbackError) return jsonResponse(options.feedbackError, 403);
      return jsonResponse(
        { feedback_id: "00000000-0000-4000-8000-000000000002", status: "received_for_review" },
        202,
      );
    }
    return jsonResponse({}, 404);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function openAnalysis(user = userEvent.setup()) {
  render(<App />);
  await user.click(screen.getByRole("link", { name: /analyse sms/i }));
  return user;
}

async function submitFixture(user = userEvent.setup()) {
  await openAnalysis(user);
  await user.type(
    screen.getByRole("textbox", { name: /message text/i }),
    "Fictional message to inspect",
  );
  await user.click(screen.getByRole("button", { name: /analyse message/i }));
  return user;
}

describe("FinGuard frontend", () => {
  beforeEach(() => {
    setupApi();
  });

  it("navigates to the analysis page using the accessible main navigation", async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole("link", { name: /analyse sms/i }));
    expect(screen.getByRole("heading", { name: "Analyse an SMS" })).toBeVisible();
  });

  it("counts without truncating input and disables oversized submissions", async () => {
    const fetchMock = setupApi();
    const user = await openAnalysis();
    const input = screen.getByRole("textbox", { name: /message text/i });
    const longMessage = "x".repeat(2001);
    fireEvent.change(input, { target: { value: longMessage } });

    expect(input).toHaveValue(longMessage);
    const counter = input.parentElement?.querySelector(".character-count");
    expect(counter).toHaveTextContent(/2,?001\s*\/\s*2,?000/);
    expect(screen.getByRole("button", { name: /analyse message/i })).toBeDisabled();
    expect(fetchMock).not.toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/analyse"),
      expect.anything(),
    );
    await user.click(screen.getByRole("button", { name: /clear/i }));
    expect(input).toHaveValue("");
  });

  it("renders a successful backend analysis and sends only on explicit submission", async () => {
    const fetchMock = setupApi();
    const user = await openAnalysis();
    const input = screen.getByRole("textbox", { name: /message text/i });
    await user.type(input, "Fictional account alert for review");
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith("/api/v1/analyse"))).toBe(false);
    await user.click(screen.getByRole("button", { name: /analyse message/i }));

    expect(await screen.findByRole("heading", { name: "High risk" })).toBeVisible();
    expect(screen.getByText("Fixture rationale: independent verification is recommended.")).toBeVisible();
    expect(screen.getByRole("heading", { name: "Explainable AI" })).toBeVisible();
    expect(screen.getAllByText(/Contribution 1 ·/)).toHaveLength(2);
    expect(
      screen.getByRole("img", { name: /supports historical spam prediction, contribution 1\.2500/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("img", { name: /opposes historical spam prediction, contribution -0\.3000/i }),
    ).toBeInTheDocument();
    const analyseCall = fetchMock.mock.calls.find(([url]) =>
      String(url).endsWith("/api/v1/analyse"),
    );
    expect(JSON.parse(String(analyseCall?.[1]?.body))).toEqual({
      message: "Fictional account alert for review",
    });
  });

  it("renders observed financial threat categories with protective advice", async () => {
    await submitFixture();
    expect(
      await screen.findByRole("heading", {
        name: "Observed Financial Threat Categories",
      }),
    ).toBeVisible();
    expect(
      screen.getByRole("heading", {
        name: "Suspicious transaction alert indicators",
      }),
    ).toBeVisible();
    expect(screen.getAllByText(/fixture-indicator/i).length).toBeGreaterThan(0);
    expect(
      screen.getAllByText(/Verify using an independently obtained official channel/i).length,
    ).toBeGreaterThan(0);
  });

  it("renders a no-observed-category outcome without claiming safety", async () => {
    const fixture = analysisFixture("LOW_OBSERVED_RISK");
    fixture.financial_threat_categories = {
      mapping_version: "fixture-threat-categories",
      observed_categories: [],
      no_observed_category: {
        id: "NO_OBSERVED_CATEGORY",
        name: "No observed financial threat category",
        description: "No supported category is evidenced.",
        supporting_indicator_ids: [],
        privacy_safe_explanation: "This is not evidence that the message is safe.",
        recommendation_ids: [],
      },
    };
    setupApi({ analysis: fixture });
    await submitFixture();

    expect(
      await screen.findByText("No observed financial threat category"),
    ).toBeVisible();
    expect(screen.getByText(/not evidence that the message is safe/i)).toBeVisible();
  });

  it("renders returned suspicious markup as inert text", async () => {
    const hostile = '<img src=x onerror="alert(1)">';
    const fixture = analysisFixture();
    fixture.financial_risk.summary = hostile;
    setupApi({ analysis: fixture });
    await submitFixture();

    expect(await screen.findByText(hostile)).toBeVisible();
    expect(document.querySelector("img")).toBeNull();
    expect(document.querySelector("[onerror]")).toBeNull();
  });

  it("covers each backend risk outcome and leaves a missing index absent", () => {
    const levels: AnalysisResponse["financial_risk"]["risk_level"][] = [
      "LOW_OBSERVED_RISK",
      "MEDIUM_RISK",
      "HIGH_RISK",
      "INSUFFICIENT_EVIDENCE",
    ];
    const low = render(
      <RiskAssessment
        risk={{
          ...analysisFixture("LOW_OBSERVED_RISK").financial_risk,
          risk_index: null,
        }}
      />,
    );
    expect(screen.getByText(/few configured risk indicators/i)).toBeVisible();
    expect(screen.queryByText("0/100")).not.toBeInTheDocument();
    low.unmount();

    for (const level of levels.slice(1)) {
      const fixture = analysisFixture(level);
      const { unmount } = render(
        <RiskAssessment risk={{ ...fixture.financial_risk, risk_index: null }} />,
      );
      expect(screen.getByRole("heading", { name: /risk|evidence/i })).toBeVisible();
      expect(screen.queryByText("0/100")).not.toBeInTheDocument();
      unmount();
    }
  });

  it("reports a model-unavailable response without inventing a result", async () => {
    setupApi({
      analysisStatus: 503,
      analysisError: {
        error: {
          code: "ANALYSIS_UNAVAILABLE",
          message: "Required analysis components are unavailable.",
          request_id: "fixture",
        },
      },
    });
    const user = await openAnalysis();
    await user.type(screen.getByRole("textbox", { name: /message text/i }), "Fictional message");
    await user.click(screen.getByRole("button", { name: /analyse message/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/No result was generated/);
    expect(screen.queryByRole("heading", { name: "High risk" })).not.toBeInTheDocument();
  });

  it("shows degraded database persistence and suppresses unavailable feedback controls", async () => {
    const degraded = {
      ...readinessFixture,
      status: "degraded" as const,
      components: {
        ...readinessFixture.components,
        database: "unavailable" as const,
        persistence: "unavailable" as const,
      },
    };
    const analysis = analysisFixture();
    analysis.persistence_status = "unavailable";
    analysis.analysis_id = null;
    analysis.feedback_capability = null;
    setupApi({ readiness: degraded, analysis });
    await submitFixture();

    expect(await screen.findByRole("heading", { name: "High risk" })).toBeVisible();
    expect(screen.getByText(/persistence was unavailable/i)).toBeVisible();
    expect(screen.queryByRole("heading", { name: /share feedback/i })).not.toBeInTheDocument();
    expect(screen.getByText("Service degraded")).toBeVisible();
  });

  it("requires consent and submits only structured feedback with the transient capability", async () => {
    const fetchMock = setupApi();
    const user = await submitFixture();
    const submit = await screen.findByRole("button", { name: /submit feedback/i });
    expect(submit).toBeDisabled();
    await user.click(
      screen.getByRole("checkbox", {
        name: /consent to submitting this structured feedback/i,
      }),
    );
    await user.click(submit);

    expect(await screen.findByRole("status")).toHaveTextContent(/received for human review/i);
    const feedbackCall = fetchMock.mock.calls.find(([url]) =>
      String(url).endsWith("/api/v1/feedback"),
    );
    const body = JSON.parse(String(feedbackCall?.[1]?.body));
    expect(body).toMatchObject({
      capability_token: "fixture_capability_only_not_a_secret_value_123456",
      feedback_type: "unsure",
      consent: true,
    });
    expect(body).not.toHaveProperty("message");
    expect(body).not.toHaveProperty("comment");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });

  it("shows rejected feedback without exposing the capability in rendered text", async () => {
    setupApi({
      feedbackError: {
        error: {
          code: "INVALID_FEEDBACK_CAPABILITY",
          message: "Feedback capability is invalid.",
          request_id: "fixture",
        },
      },
    });
    const user = await submitFixture();
    await user.click(
      screen.getByRole("checkbox", {
        name: /consent to submitting this structured feedback/i,
      }),
    );
    await user.click(screen.getByRole("button", { name: /submit feedback/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/expired or is invalid/i);
    expect(screen.queryByText(/fixture_capability/i)).not.toBeInTheDocument();
  });

  it("prevents duplicate analysis submissions while a request is pending", async () => {
    let release!: (response: Response) => void;
    const pending = new Promise<Response>((resolve) => {
      release = resolve;
    });
    const fetchMock = setupApi({ pendingAnalysis: pending });
    const user = await openAnalysis();
    await user.type(screen.getByRole("textbox", { name: /message text/i }), "Fictional message");
    const button = screen.getByRole("button", { name: /analyse message/i });
    await user.click(button);
    expect(button).toBeDisabled();
    fireEvent.click(button);

    const calls = fetchMock.mock.calls.filter(([url]) =>
      String(url).endsWith("/api/v1/analyse"),
    );
    expect(calls).toHaveLength(1);
    release(await jsonResponse(analysisFixture()));
    expect(await screen.findByRole("heading", { name: "High risk" })).toBeVisible();
  });

  it("rejects undocumented response structures at the API boundary", async () => {
    vi.stubGlobal("fetch", vi.fn(() => jsonResponse({ unexpected: true })));
    await expect(analyseMessage("fictional message")).rejects.toMatchObject({
      code: "UNEXPECTED_RESPONSE",
    } satisfies Partial<ApiError>);
  });

  it("renders the administrator login route", async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole("link", { name: /administrator/i }));
    expect(
      screen.getByRole("heading", { name: /administrator sign in/i }),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeVisible();
  });

  it("rejects non-loopback API targets to prevent sending SMS externally", () => {
    expect(resolveApiBaseURL("https://api.example.com")).toBeNull();
    expect(resolveApiBaseURL("http://127.0.0.1:8000")).toBe("http://127.0.0.1:8000");
    expect(resolveApiBaseURL(undefined)).toBe("http://127.0.0.1:8000");
  });
});
