import type { DataResponse, PaginatedResponse } from "@/types/api";
import type { Organization, User } from "@/types/domain";
import { apiClient } from "./client";

export interface OrganizationCreatePayload {
  name: string;
  slug: string;
  description?: string;
  website?: string;
}

export interface OrganizationUpdatePayload {
  name?: string;
  description?: string;
  website?: string;
  logo_url?: string;
  is_active?: boolean;
}

export interface StaffInvitePayload {
  email: string;
  password: string;
  full_name: string;
}

export const organizationsApi = {
  list: (page: number, pageSize = 20) =>
    apiClient.get<PaginatedResponse<Organization>>("/organizations", { params: { page, page_size: pageSize } }),

  get: (id: string) => apiClient.get<DataResponse<Organization>>(`/organizations/${id}`),

  create: (payload: OrganizationCreatePayload) => apiClient.post<DataResponse<Organization>>("/organizations", payload),

  update: (id: string, payload: OrganizationUpdatePayload) =>
    apiClient.patch<DataResponse<Organization>>(`/organizations/${id}`, payload),

  inviteStaff: (id: string, payload: StaffInvitePayload) =>
    apiClient.post<DataResponse<User>>(`/organizations/${id}/staff`, payload),
};
