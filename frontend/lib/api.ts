/**
 * Axios API client — credentials: 'include' so httpOnly JWT cookies
 * are automatically sent with every request.
 */
import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { useServerStatus } from "@/lib/server-status";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5000/api/v1";

export const api = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,          // send httpOnly cookies
  headers: { "Content-Type": "application/json" },
  // The free-tier backend can take ~50 s to wake from sleep, so allow a full minute.
  timeout: 60_000,
});

/* ------------------------------------------------------------------ */
/* Slow-request tracking + safe retries (cold starts)                  */
/* ------------------------------------------------------------------ */
const SLOW_AFTER_MS = 4_000;       // show the "waking up" notice after this long
const MAX_RETRIES = 2;             // extra attempts for GET/HEAD only
const RETRY_DELAYS_MS = [2_000, 5_000];

type TrackedConfig = InternalAxiosRequestConfig & {
  _slowTimer?: ReturnType<typeof setTimeout>;
  _slowShown?: boolean;
  _retryCount?: number;
  _retried?: boolean;
};

const slowIds = new Set<TrackedConfig>();

function startTracking(config: TrackedConfig) {
  if (typeof window === "undefined") return;
  config._slowTimer = setTimeout(() => {
    config._slowShown = true;
    slowIds.add(config);
    useServerStatus.getState().setWaking(true);
  }, SLOW_AFTER_MS);
}

function stopTracking(config?: TrackedConfig) {
  if (!config) return;
  if (config._slowTimer) clearTimeout(config._slowTimer);
  config._slowTimer = undefined;
  if (slowIds.delete(config) && slowIds.size === 0) {
    useServerStatus.getState().setWaking(false);
  }
}

/** Only requests that cannot change anything on the server are retried. */
function isRetryable(error: AxiosError, config?: TrackedConfig): boolean {
  if (!config) return false;
  const method = (config.method ?? "get").toLowerCase();
  if (method !== "get" && method !== "head") return false;
  if ((config._retryCount ?? 0) >= MAX_RETRIES) return false;
  const status = error.response?.status;
  // No response at all (timeout / network drop) or a gateway error while the host wakes up.
  return !error.response || status === 502 || status === 503 || status === 504;
}

/* ------------------------------------------------------------------ */
/* Request interceptor — double-submit CSRF header                     */
/* ------------------------------------------------------------------ */
function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
  return m ? decodeURIComponent(m[1]) : undefined;
}

api.interceptors.request.use((config) => {
  startTracking(config as TrackedConfig);
  const method = (config.method ?? "get").toLowerCase();
  if (method !== "get" && method !== "head" && method !== "options") {
    const name = config.url?.startsWith("/auth/refresh") ? "csrf_refresh_token" : "csrf_access_token";
    const token = readCookie(name);
    if (token) config.headers.set("X-CSRF-TOKEN", token);
  }
  return config;
});

/* ------------------------------------------------------------------ */
/* Response interceptor — handle 401 globally                          */
/* ------------------------------------------------------------------ */
api.interceptors.response.use(
  (res) => {
    stopTracking(res.config as TrackedConfig);
    return res;
  },
  async (error) => {
    stopTracking(error.config as TrackedConfig);

    if (isRetryable(error, error.config)) {
      const cfg = error.config as TrackedConfig;
      const attempt = (cfg._retryCount ?? 0) + 1;
      cfg._retryCount = attempt;
      await new Promise((r) => setTimeout(r, RETRY_DELAYS_MS[attempt - 1] ?? 5_000));
      return api(cfg);
    }

    const status = error.response?.status;

    const url: string = error.config?.url ?? "";
    // Auth endpoints (login, 2FA, refresh…) return 401 for bad credentials;
    // refreshing/redirecting there would swallow the error message.
    const isAuthCall = url.startsWith("/auth/");

    if (status === 401 && !isAuthCall && !error.config?._retried) {
      error.config._retried = true;
      // Try to refresh once
      try {
        await api.post("/auth/refresh");
        // Retry the original request
        return api(error.config);
      } catch {
        // Refresh failed → user must log in again
        if (typeof window !== "undefined") {
          window.location.href = "/auth/login";
        }
      }
    }

    return Promise.reject(error);
  }
);

/* ------------------------------------------------------------------ */
/* Typed helpers                                                        */
/* ------------------------------------------------------------------ */
export async function get<T>(path: string, params?: Record<string, unknown>) {
  const { data } = await api.get<T>(path, { params });
  return data;
}

export async function post<T>(
  path: string,
  body?: unknown,
  headers?: Record<string, string>,
) {
  const { data } = await api.post<T>(path, body, headers ? { headers } : undefined);
  return data;
}

export async function patch<T>(path: string, body?: unknown) {
  const { data } = await api.patch<T>(path, body);
  return data;
}

export async function del<T>(path: string) {
  const { data } = await api.delete<T>(path);
  return data;
}
