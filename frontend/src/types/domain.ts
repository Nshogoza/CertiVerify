export type UserRole = "ADMIN" | "ORGANIZATION" | "RECIPIENT";

export type CertificateStatus = "ACTIVE" | "REVOKED" | "EXPIRED";

export type VerificationResult = "VALID" | "REVOKED" | "EXPIRED" | "INVALID";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  organization_id: string | null;
  is_active: boolean;
  is_verified: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  website: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Certificate {
  id: string;
  organization_id: string;
  recipient_name: string;
  recipient_email: string;
  title: string;
  description: string | null;
  issue_date: string;
  expiry_date: string | null;
  status: CertificateStatus;
  qr_code_path: string | null;
  pdf_path: string | null;
  created_at: string;
}

export interface VerificationResponse {
  result: VerificationResult;
  certificate_id: string | null;
  certificate_title: string | null;
  recipient_name: string | null;
  organization_name: string | null;
  issue_date: string | null;
  expiry_date: string | null;
  revocation_reason: string | null;
}

export interface MonthlyCount {
  month: string;
  count: number;
}

export interface OrganizationDashboard {
  certificates_issued: number;
  active_certificates: number;
  revoked_certificates: number;
  expired_certificates: number;
  verification_requests: number;
  monthly_certificates_issued: MonthlyCount[];
}

export interface AdminDashboard {
  total_users: number;
  total_organizations: number;
  total_certificates: number;
  total_verification_requests: number;
  verification_results_breakdown: Record<string, number>;
  monthly_certificates_issued: MonthlyCount[];
  monthly_new_users: MonthlyCount[];
}

export interface AuditLog {
  id: string;
  user_id: string | null;
  action: string;
  entity_type: string | null;
  entity_id: string | null;
  audit_metadata: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}
