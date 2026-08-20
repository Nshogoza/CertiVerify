import type { DataResponse } from "@/types/api";
import type { AdminDashboard, OrganizationDashboard } from "@/types/domain";
import { apiClient } from "./client";

export const analyticsApi = {
  organization: (organizationId: string) =>
    apiClient.get<DataResponse<OrganizationDashboard>>(`/analytics/organizations/${organizationId}`),

  admin: () => apiClient.get<DataResponse<AdminDashboard>>("/analytics/admin"),
};
