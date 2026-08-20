import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { analyticsApi } from "@/api/analytics";
import { certificatesApi } from "@/api/certificates";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { FullPageSpinner, Spinner } from "@/components/ui/Spinner";
import { useAuth } from "@/context/AuthContext";

function Ledger({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="border border-ink-900/15 bg-paper-50 px-5 py-4">
      <p className="text-xs font-semibold uppercase tracking-wider text-ink-500">{label}</p>
      <p className="mt-2 font-display text-3xl font-semibold text-ink-900">{value}</p>
    </div>
  );
}

function MonthlyChart({ title, data }: { title: string; data: { month: string; count: number }[] }) {
  const max = Math.max(1, ...data.map((d) => d.count));
  const width = 480;
  const height = 120;
  const barGap = 8;
  const barWidth = data.length > 0 ? Math.min(36, (width - barGap * (data.length - 1)) / data.length) : 0;

  return (
    <Card>
      <CardBody>
        <p className="text-xs font-semibold uppercase tracking-wider text-ink-500">{title}</p>
        {data.length === 0 ? (
          <p className="mt-6 text-sm text-ink-300">No entries recorded yet.</p>
        ) : (
          <svg viewBox={`0 0 ${width} ${height + 20}`} className="mt-4 w-full" preserveAspectRatio="xMinYMin meet">
            <line x1="0" y1={height} x2={width} y2={height} stroke="currentColor" className="text-ink-900/15" />
            {data.map((point, i) => {
              const barHeight = Math.max(2, (point.count / max) * (height - 8));
              const x = i * (barWidth + barGap);
              return (
                <g key={point.month}>
                  <rect
                    x={x}
                    y={height - barHeight}
                    width={barWidth}
                    height={barHeight}
                    className="fill-seal-600"
                  />
                  <text
                    x={x + barWidth / 2}
                    y={height + 16}
                    textAnchor="middle"
                    className="fill-ink-500 font-mono"
                    style={{ fontSize: 9 }}
                  >
                    {point.month.slice(5)}
                  </text>
                </g>
              );
            })}
          </svg>
        )}
      </CardBody>
    </Card>
  );
}

function RecentCertificates() {
  const { data, isLoading } = useQuery({
    queryKey: ["certificates", "recent"],
    queryFn: () => certificatesApi.list({ page: 1, page_size: 5 }).then((r) => r.data),
  });

  return (
    <Card>
      <CardHeader className="flex items-center justify-between">
        <h2 className="font-display font-semibold text-ink-900">Recent Entries</h2>
        <Link to="/certificates" className="text-xs font-semibold uppercase tracking-wide text-seal-600 hover:underline">
          View all
        </Link>
      </CardHeader>
      {isLoading && (
        <div className="flex justify-center py-10">
          <Spinner />
        </div>
      )}
      {!isLoading && data?.data.length === 0 && <EmptyState title="No certificates issued yet" />}
      {!isLoading && data && data.data.length > 0 && (
        <ul className="divide-y divide-ink-900/10">
          {data.data.map((cert) => (
            <li key={cert.id}>
              <Link
                to={`/certificates/${cert.id}`}
                className="flex items-center justify-between gap-4 px-5 py-3 transition-colors hover:bg-ink-900/[0.02]"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-ink-900">{cert.recipient_name}</p>
                  <p className="truncate text-xs text-ink-500">{cert.title}</p>
                </div>
                <div className="flex shrink-0 items-center gap-4">
                  <span className="font-mono text-xs text-ink-500">{cert.issue_date}</span>
                  <StatusBadge status={cert.status} />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function AdminDashboard() {
  const { data, isLoading } = useQuery({
    queryKey: ["analytics", "admin"],
    queryFn: () => analyticsApi.admin().then((r) => r.data.data),
  });

  if (isLoading || !data) return <FullPageSpinner />;

  return (
    <div className="space-y-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Registrar's Office</p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Platform Ledger</h1>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Ledger label="Total Users" value={data.total_users} />
        <Ledger label="Total Organizations" value={data.total_organizations} />
        <Ledger label="Total Certificates" value={data.total_certificates} />
        <Ledger label="Verification Requests" value={data.total_verification_requests} />
      </div>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <MonthlyChart title="Certificates issued per month" data={data.monthly_certificates_issued} />
        <MonthlyChart title="New users per month" data={data.monthly_new_users} />
      </div>
      <RecentCertificates />
    </div>
  );
}

function OrganizationDashboard({ organizationId }: { organizationId: string }) {
  const { data, isLoading } = useQuery({
    queryKey: ["analytics", "organization", organizationId],
    queryFn: () => analyticsApi.organization(organizationId).then((r) => r.data.data),
  });

  if (isLoading || !data) return <FullPageSpinner />;

  return (
    <div className="space-y-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Organization Ledger</p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Dashboard</h1>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Ledger label="Certificates Issued" value={data.certificates_issued} />
        <Ledger label="Active" value={data.active_certificates} />
        <Ledger label="Revoked" value={data.revoked_certificates} />
        <Ledger label="Verification Requests" value={data.verification_requests} />
      </div>
      <MonthlyChart title="Certificates issued per month" data={data.monthly_certificates_issued} />
      <RecentCertificates />
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  if (!user) return null;

  if (user.role === "ADMIN") return <AdminDashboard />;
  if (user.role === "ORGANIZATION" && user.organization_id) {
    return <OrganizationDashboard organizationId={user.organization_id} />;
  }

  return (
    <Card>
      <CardBody>
        <p className="text-ink-700">Welcome back, {user.full_name}. See your certificates from the menu above.</p>
      </CardBody>
    </Card>
  );
}
