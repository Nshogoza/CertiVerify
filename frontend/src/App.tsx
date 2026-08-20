import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import { ToastProvider } from "@/context/ToastContext";
import AuditLogsPage from "@/pages/AuditLogsPage";
import DashboardPage from "@/pages/DashboardPage";
import ForgotPasswordPage from "@/pages/ForgotPasswordPage";
import LandingPage from "@/pages/LandingPage";
import LoginPage from "@/pages/LoginPage";
import NotFoundPage from "@/pages/NotFoundPage";
import ProfilePage from "@/pages/ProfilePage";
import RegisterPage from "@/pages/RegisterPage";
import ResetPasswordPage from "@/pages/ResetPasswordPage";
import SettingsPage from "@/pages/SettingsPage";
import VerifyCertificatePage from "@/pages/VerifyCertificatePage";
import CertificateDetailPage from "@/pages/certificates/CertificateDetailPage";
import CertificatesListPage from "@/pages/certificates/CertificatesListPage";
import CreateCertificatePage from "@/pages/certificates/CreateCertificatePage";
import EditCertificatePage from "@/pages/certificates/EditCertificatePage";
import OrganizationDetailPage from "@/pages/organizations/OrganizationDetailPage";
import OrganizationsListPage from "@/pages/organizations/OrganizationsListPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <BrowserRouter>
          <AuthProvider>
            <Routes>
              {/* Public routes */}
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/verify/:certificateId" element={<VerifyCertificatePage />} />

              {/* Authenticated routes */}
              <Route
                element={
                  <ProtectedRoute>
                    <AppShell />
                  </ProtectedRoute>
                }
              >
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/settings" element={<SettingsPage />} />

                <Route path="/certificates" element={<CertificatesListPage />} />
                <Route
                  path="/certificates/new"
                  element={
                    <ProtectedRoute allowedRoles={["ADMIN", "ORGANIZATION"]}>
                      <CreateCertificatePage />
                    </ProtectedRoute>
                  }
                />
                <Route path="/certificates/:certificateId" element={<CertificateDetailPage />} />
                <Route
                  path="/certificates/:certificateId/edit"
                  element={
                    <ProtectedRoute allowedRoles={["ADMIN", "ORGANIZATION"]}>
                      <EditCertificatePage />
                    </ProtectedRoute>
                  }
                />

                <Route
                  path="/organizations"
                  element={
                    <ProtectedRoute allowedRoles={["ADMIN"]}>
                      <OrganizationsListPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/organizations/:organizationId"
                  element={
                    <ProtectedRoute allowedRoles={["ADMIN", "ORGANIZATION"]}>
                      <OrganizationDetailPage />
                    </ProtectedRoute>
                  }
                />

                <Route
                  path="/audit-logs"
                  element={
                    <ProtectedRoute allowedRoles={["ADMIN"]}>
                      <AuditLogsPage />
                    </ProtectedRoute>
                  }
                />
              </Route>

              <Route path="/404" element={<NotFoundPage />} />
              <Route path="*" element={<Navigate to="/404" replace />} />
            </Routes>
          </AuthProvider>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}

export default App;
