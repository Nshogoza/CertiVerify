import type { DataResponse, PaginatedResponse } from "@/types/api";
import type { User, UserRole } from "@/types/domain";
import { apiClient } from "./client";

export const usersApi = {
  me: () => apiClient.get<DataResponse<User>>("/users/me"),

  updateProfile: (full_name: string) => apiClient.patch<DataResponse<User>>("/users/me", { full_name }),

  changePassword: (current_password: string, new_password: string) =>
    apiClient.post("/users/me/change-password", { current_password, new_password }),

  list: (page: number, pageSize = 20, role?: UserRole) =>
    apiClient.get<PaginatedResponse<User>>("/users", { params: { page, page_size: pageSize, role } }),

  adminCreate: (payload: { email: string; password: string; full_name: string; role: UserRole; organization_id?: string }) =>
    apiClient.post<DataResponse<User>>("/users", payload),

  adminUpdate: (id: string, payload: { full_name?: string; is_active?: boolean; role?: UserRole; organization_id?: string }) =>
    apiClient.patch<DataResponse<User>>(`/users/${id}`, payload),
};
