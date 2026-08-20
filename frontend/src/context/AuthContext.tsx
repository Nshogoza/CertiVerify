import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { authApi } from "@/api/auth";
import { refreshAccessToken, registerSessionExpiredHandler } from "@/api/client";
import { tokenStore } from "@/api/tokenStore";
import type { AuthTokens, User } from "@/types/domain";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshCurrentUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const applyTokens = useCallback((tokens: AuthTokens) => {
    tokenStore.setAccessToken(tokens.access_token);
    tokenStore.setRefreshToken(tokens.refresh_token);
    setUser(tokens.user);
  }, []);

  const logout = useCallback(async () => {
    const refreshToken = tokenStore.getRefreshToken();
    tokenStore.clear();
    setUser(null);
    if (refreshToken) {
      try {
        await authApi.logout(refreshToken);
      } catch {
        // Best-effort — the tokens are already cleared client-side either way.
      }
    }
  }, []);

  useEffect(() => {
    registerSessionExpiredHandler(() => {
      tokenStore.clear();
      setUser(null);
    });
  }, []);

  useEffect(() => {
    if (!tokenStore.getRefreshToken()) {
      setIsLoading(false);
      return;
    }

    // Goes through the same de-duplicated `refreshAccessToken` the 401
    // interceptor uses (see client.ts) rather than posting to /auth/refresh
    // directly — this effect runs twice back-to-back under React 18
    // StrictMode in development, and two concurrent callers racing to
    // rotate the same refresh token is a real bug, not just StrictMode
    // noise (see the comment on `refreshAccessToken`).
    refreshAccessToken()
      .then((tokens) => {
        if (tokens) applyTokens(tokens);
      })
      .finally(() => setIsLoading(false));
  }, [applyTokens]);

  const login = useCallback(
    async (email: string, password: string) => {
      const response = await authApi.login({ email, password });
      applyTokens(response.data.data);
    },
    [applyTokens],
  );

  const register = useCallback(async (email: string, password: string, fullName: string) => {
    await authApi.register({ email, password, full_name: fullName });
  }, []);

  const refreshCurrentUser = useCallback(async () => {
    const response = await authApi.me();
    setUser(response.data.data);
  }, []);

  const value = useMemo(
    () => ({ user, isLoading, login, register, logout, refreshCurrentUser }),
    [user, isLoading, login, register, logout, refreshCurrentUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components -- hook is intentionally co-located with its provider
export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within an AuthProvider");
  return context;
}
