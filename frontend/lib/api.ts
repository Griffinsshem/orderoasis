/**
 * Axios API client — credentials: 'include' so httpOnly JWT cookies
 * are automatically sent with every request.
 */
import axios from "axios";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5000/api/v1";

export const api = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,          // send httpOnly cookies
  headers: { "Content-Type": "application/json" },
  timeout: 15_000,
});

/* ------------------------------------------------------------------ */
/* Response interceptor — handle 401 globally                          */
/* ------------------------------------------------------------------ */
api.interceptors.response.use(
  (res) => res,
  async (error) => {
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

export async function post<T>(path: string, body?: unknown) {
  const { data } = await api.post<T>(path, body);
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
