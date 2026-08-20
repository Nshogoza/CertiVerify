import type { PaginatedResponse } from "@/types/api";
import type { AuditLog } from "@/types/domain";
import { apiClient } from "./client";

export const auditLogsApi = {
  list: (page: number, pageSize = 20) =>
    apiClient.get<PaginatedResponse<AuditLog>>("/audit-logs", { params: { page, page_size: pageSize } }),
};
