import { useCallback, useEffect, useRef, useState } from "react";
import {
  getHealth,
  getModelInfo,
  getReadiness,
  getRiskInfo,
} from "../services/api";
import type { ServiceStatus } from "../types/api";

const initialStatus: ServiceStatus = {
  health: null,
  readiness: null,
  model: null,
  risk: null,
  checkedAt: null,
  error: null,
};

export function useServiceStatus() {
  const [status, setStatus] = useState<ServiceStatus>(initialStatus);
  const activeRequest = useRef<AbortController | null>(null);

  const refresh = useCallback(() => {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;

    void Promise.allSettled([
      getHealth(controller.signal),
      getReadiness(controller.signal),
      getModelInfo(controller.signal),
      getRiskInfo(controller.signal),
    ]).then(([health, readiness, model, risk]) => {
      if (controller.signal.aborted) return;
      const rejected = [health, readiness, model, risk].some(
        (result) => result.status === "rejected",
      );
      setStatus({
        health: health.status === "fulfilled" ? health.value : null,
        readiness: readiness.status === "fulfilled" ? readiness.value : null,
        model: model.status === "fulfilled" ? model.value : null,
        risk: risk.status === "fulfilled" ? risk.value : null,
        checkedAt: new Date(),
        error: rejected
          ? "Some service information could not be loaded. You can retry analysis when the API is available."
          : null,
      });
    });
  }, []);

  useEffect(() => {
    refresh();
    const interval = window.setInterval(refresh, 30000);
    return () => {
      window.clearInterval(interval);
      activeRequest.current?.abort();
    };
  }, [refresh]);

  return { status, refresh };
}
