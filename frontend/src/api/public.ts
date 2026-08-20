import axios from "axios";

import type { DataResponse } from "@/types/api";
import type { VerificationResponse } from "@/types/domain";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

// Deliberately a plain axios call, not `apiClient` — this is the one page in
// the app that must work with zero authentication and must never attempt a
// token refresh or attach an Authorization header.
export const publicApi = {
  verify: (certificateId: string, token: string) =>
    axios.get<DataResponse<VerificationResponse>>(`${API_BASE_URL}/public/verify/${certificateId}`, {
      params: { token },
    }),
};
