import type { HealthResponse, SimulationParams, SimulationResult, StateRow } from "../types";

const API_URL = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");
const TIMEOUT = Number(import.meta.env.VITE_API_TIMEOUT_MS || 30_000);

export class ApiError extends Error {
  constructor(message: string, public status?: number) { super(message); this.name = "ApiError"; }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), TIMEOUT);
  try {
    const response = await fetch(`${API_URL}${path}`, {
      ...init,
      signal: controller.signal,
      headers: { "Content-Type": "application/json", Accept: "application/json", ...init?.headers },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null) as { message?: string; detail?: string } | null;
      throw new ApiError(body?.message || body?.detail || `Error HTTP ${response.status}`, response.status);
    }
    return response.json() as Promise<T>;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") throw new ApiError("El backend tardó demasiado en responder.");
    throw new ApiError("No se pudo conectar con el backend. Revisá VITE_API_URL y que el servidor esté iniciado.");
  } finally { window.clearTimeout(timer); }
}

export const api = {
  health: () => request<HealthResponse>("/health"),
  createSimulation: (params: SimulationParams) => request<SimulationResult>("/simulations", { method: "POST", body: JSON.stringify(params) }),
  getSimulation: (id: string) => request<SimulationResult>(`/simulations/${encodeURIComponent(id)}`),
  getRows: (id: string, desde: number, cantidad: number) => request<StateRow[]>(`/simulations/${encodeURIComponent(id)}/rows?desde=${desde}&cantidad=${cantidad}`),
  exportUrl: (id: string) => `${API_URL}/simulations/${encodeURIComponent(id)}/export`,
};
