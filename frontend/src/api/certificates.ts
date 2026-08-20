import type { DataResponse, PaginatedResponse } from "@/types/api";
import type { Certificate, CertificateStatus } from "@/types/domain";
import { apiClient } from "./client";

export interface CertificateCreatePayload {
  recipient_name: string;
  recipient_email: string;
  title: string;
  description?: string;
  issue_date: string;
  expiry_date?: string;
}

export interface CertificateUpdatePayload {
  title?: string;
  description?: string;
  expiry_date?: string;
}

export interface CertificateListParams {
  page: number;
  page_size?: number;
  status?: CertificateStatus;
  search?: string;
}

export const certificatesApi = {
  list: ({ page, page_size = 20, status, search }: CertificateListParams) =>
    apiClient.get<PaginatedResponse<Certificate>>("/certificates", {
      params: { page, page_size, status, search },
    }),

  get: (id: string) => apiClient.get<DataResponse<Certificate>>(`/certificates/${id}`),

  create: (organizationId: string, payload: CertificateCreatePayload) =>
    apiClient.post<DataResponse<Certificate>>(`/certificates/organizations/${organizationId}`, payload),

  update: (id: string, payload: CertificateUpdatePayload) =>
    apiClient.patch<DataResponse<Certificate>>(`/certificates/${id}`, payload),

  revoke: (id: string, reason: string) =>
    apiClient.post<DataResponse<Certificate>>(`/certificates/${id}/revoke`, { reason }),

  // The download endpoint requires the bearer token, so a plain <a href> link
  // won't work — fetch the PDF as a blob (auth header attached by the
  // request interceptor) and hand the caller an object URL to save/open.
  downloadPdf: async (id: string): Promise<Blob> => {
    const response = await apiClient.get(`/certificates/${id}/download`, { responseType: "blob" });
    return response.data as Blob;
  },
};
