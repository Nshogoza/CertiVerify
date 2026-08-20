import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";

import type { ApiErrorBody, DataResponse } from "@/types/api";
import type { AuthTokens } from "@/types/domain";
import { tokenStore } from "./tokenStore";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export const apiClient = axios.create({ baseURL: API_BASE_URL });

/** Set once AuthProvider mounts, so the interceptor can force a redirect
 * when even the refresh token has expired — the client has no router
 * context of its own. */
let onSessionExpired: (() => void) | null = null;
export function registerSessionExpiredHandler(handler: () => void): void {
  onSessionExpired = handler;
}

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = tokenStore.getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise: Promise<AuthTokens | null> | null = null;

/**
 * Exchanges the stored refresh token for a new access+refresh pair.
 *
 * Deliberately funnels through a single module-level `refreshPromise` no
 * matter who calls it (the 401 interceptor below, or `AuthContext`'s
 * mount-time session restore) — the refresh endpoint *rotates* the token on
 * every call, so two concurrent callers racing with the same stored token
 * is not just wasteful, it's actively destructive: the loser's request
 * reuses a token the winner has already rotated away, which the backend
 * correctly treats as theft and revokes the *entire* chain — including the
 * session the winner just established. This is exactly what React 18
 * StrictMode's double-invoked effects exposed in development, and it's a
 * real risk in production too (e.g. two tabs restoring a session at once).
 */
export function refreshAccessToken(): Promise<AuthTokens | null> {
  refreshPromise ??= performRefresh().finally(() => {
    refreshPromise = null;
  });
  return refreshPromise;
}

async function performRefresh(): Promise<AuthTokens | null> {
  const refreshToken = tokenStore.getRefreshToken();
  if (!refreshToken) return null;

  try {
    const response = await axios.post<DataResponse<AuthTokens>>(`${API_BASE_URL}/auth/refresh`, {
      refresh_token: refreshToken,
    });
    const tokens = response.data.data;
    tokenStore.setAccessToken(tokens.access_token);
    tokenStore.setRefreshToken(tokens.refresh_token);
    return tokens;
  } catch {
    tokenStore.clear();
    return null;
  }
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiErrorBody>) => {
    const originalRequest = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
    const isAuthEndpoint = originalRequest?.url?.includes("/auth/login") || originalRequest?.url?.includes("/auth/refresh");

    if (error.response?.status === 401 && originalRequest && !originalRequest._retry && !isAuthEndpoint) {
      originalRequest._retry = true;

      const tokens = await refreshAccessToken();

      if (tokens) {
        originalRequest.headers.Authorization = `Bearer ${tokens.access_token}`;
        return apiClient(originalRequest);
      }

      onSessionExpired?.();
    }

    return Promise.reject(error);
  },
);

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const body = error.response?.data as ApiErrorBody | undefined;
    if (body?.error?.message) return body.error.message;
  }
  return "Something went wrong. Please try again.";
}
