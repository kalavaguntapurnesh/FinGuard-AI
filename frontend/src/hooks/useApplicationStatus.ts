import { useOutletContext } from "react-router-dom";
import type { ServiceStatus } from "../types/api";

export function useApplicationStatus() {
  return useOutletContext<{ status: ServiceStatus; refresh: () => void }>();
}
