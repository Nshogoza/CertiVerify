import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { auditLogsApi } from "@/api/auditLogs";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Pagination } from "@/components/ui/Pagination";
import { Spinner } from "@/components/ui/Spinner";

export default function AuditLogsPage() {
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ["audit-logs", page],
    queryFn: () => auditLogsApi.list(page, 20).then((r) => r.data),
  });

  return (
    <div className="space-y-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Chain of Custody</p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Audit Logs</h1>
      </div>

      <Card>
        {isLoading && (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        )}

        {!isLoading && data?.data.length === 0 && <EmptyState title="No audit events yet" />}

        {!isLoading && data && data.data.length > 0 && (
          <>
            <table className="min-w-full divide-y divide-ink-900/10">
              <thead>
                <tr className="text-left text-xs font-semibold uppercase tracking-wider text-ink-500">
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Entity</th>
                  <th className="px-4 py-3">IP Address</th>
                  <th className="px-4 py-3">When</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-900/5">
                {data.data.map((log) => (
                  <tr key={log.id} className="hover:bg-ink-900/[0.02] transition-colors">
                    <td className="px-4 py-3 font-mono text-xs font-medium text-ink-900">{log.action}</td>
                    <td className="px-4 py-3 text-sm text-ink-700">
                      {log.entity_type ? `${log.entity_type} · ${log.entity_id}` : "—"}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-ink-500">{log.ip_address ?? "—"}</td>
                    <td className="px-4 py-3 font-mono text-xs text-ink-500">{new Date(log.created_at).toLocaleString()}</td>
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
