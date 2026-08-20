import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { certificatesApi } from "@/api/certificates";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Pagination } from "@/components/ui/Pagination";
import { Spinner } from "@/components/ui/Spinner";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import type { CertificateStatus } from "@/types/domain";

export default function CertificatesListPage() {
  const { user } = useAuth();
  const canIssue = user?.role === "ADMIN" || user?.role === "ORGANIZATION";

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<CertificateStatus | "">("");

  const { data, isLoading } = useQuery({
    queryKey: ["certificates", page, search, status],
    queryFn: () =>
      certificatesApi
        .list({ page, page_size: 10, search: search || undefined, status: status || undefined })
        .then((r) => r.data),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">The Register</p>
          <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Certificates</h1>
        </div>
        {canIssue && user?.organization_id && (
          <Link to={`/certificates/new?organizationId=${user.organization_id}`}>
            <Button>Issue Certificate</Button>
          </Link>
        )}
      </div>

      <div className="flex flex-wrap gap-3">
        <Input
          placeholder="Search by recipient or title…"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          className="max-w-xs"
        />
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as CertificateStatus | "");
            setPage(1);
          }}
          className="border border-ink-900/20 bg-paper-50 px-3 py-2 text-sm text-ink-900 focus:border-ink-900/40 focus:outline-none"
        >
          <option value="">All statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="REVOKED">Revoked</option>
          <option value="EXPIRED">Expired</option>
        </select>
      </div>

      <Card>
        {isLoading && (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        )}

        {!isLoading && data?.data.length === 0 && (
          <EmptyState title="No certificates found" description="Try adjusting your search or filters." />
        )}

        {!isLoading && data && data.data.length > 0 && (
          <>
            <table className="min-w-full divide-y divide-ink-900/10">
              <thead>
                <tr className="text-left text-xs font-semibold uppercase tracking-wider text-ink-500">
                  <th className="px-4 py-3">Recipient</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Issue Date</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-900/5">
                {data.data.map((cert) => (
                  <tr key={cert.id} className="hover:bg-ink-900/[0.02] transition-colors">
                    <td className="px-4 py-3 text-sm">
                      <Link to={`/certificates/${cert.id}`} className="font-medium text-seal-600 hover:underline">
                        {cert.recipient_name}
                      </Link>
                      <div className="text-xs text-ink-500">{cert.recipient_email}</div>
                    </td>
                    <td className="px-4 py-3 text-sm text-ink-700">{cert.title}</td>
                    <td className="px-4 py-3 font-mono text-xs text-ink-700">{cert.issue_date}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={cert.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination page={page} totalPages={data.meta.total_pages} onPageChange={setPage} />
          </>
        )}
      </Card>
    </div>
  );
}
