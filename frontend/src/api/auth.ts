import type { DataResponse } from "@/types/api";
import type { AuthTokens, User } from "@/types/domain";
import { apiClient } from "./client";

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
}

export const authApi = {
  register: (payload: RegisterPayload) => apiClient.post<DataResponse<User>>("/auth/register", payload),

  login: (payload: LoginPayload) => apiClient.post<DataResponse<AuthTokens>>("/auth/login", payload),

  logout: (refreshToken: string) => apiClient.post("/auth/logout", { refresh_token: refreshToken }),

  me: () => apiClient.get<DataResponse<User>>("/auth/me"),

  forgotPassword: (email: string) => apiClient.post("/auth/forgot-password", { email }),

  resetPassword: (token: string, newPassword: string) =>
    apiClient.post("/auth/reset-password", { token, new_password: newPassword }),

  verifyEmail: (token: string) => apiClient.post("/auth/verify-email", { token }),
};
