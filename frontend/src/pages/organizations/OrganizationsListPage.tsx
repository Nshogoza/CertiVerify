import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";

import { organizationsApi } from "@/api/organizations";
import { getApiErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import { Pagination } from "@/components/ui/Pagination";
import { Spinner } from "@/components/ui/Spinner";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { useToast } from "@/context/ToastContext";
import { organizationFormSchema, type OrganizationFormValues } from "@/schemas/organization";

export default function OrganizationsListPage() {
  const [page, setPage] = useState(1);
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const { data, isLoading } = useQuery({
    queryKey: ["organizations", page],
    queryFn: () => organizationsApi.list(page, 10).then((r) => r.data),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<OrganizationFormValues>({ resolver: zodResolver(organizationFormSchema) });

  const createMutation = useMutation({
    mutationFn: (values: OrganizationFormValues) =>
      organizationsApi.create({ ...values, description: values.description || undefined, website: values.website || undefined }),
    onSuccess: () => {
      showToast("Organization created.");
      setIsCreateOpen(false);
      reset();
      void queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Chartered Bodies</p>
          <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Organizations</h1>
        </div>
        <Button onClick={() => setIsCreateOpen(true)}>New Organization</Button>
      </div>

      <Card>
        {isLoading && (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        )}

        {!isLoading && data?.data.length === 0 && <EmptyState title="No organizations yet" />}

        {!isLoading && data && data.data.length > 0 && (
          <>
            <table className="min-w-full divide-y divide-ink-900/10">
              <thead>
                <tr className="text-left text-xs font-semibold uppercase tracking-wider text-ink-500">
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Slug</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-900/5">
                {data.data.map((org) => (
                  <tr key={org.id} className="hover:bg-ink-900/[0.02] transition-colors">
                    <td className="px-4 py-3 text-sm">
                      <Link to={`/organizations/${org.id}`} className="font-medium text-seal-600 hover:underline">
                        {org.name}
                      </Link>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-ink-500">{org.slug}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={org.is_active ? "ACTIVE" : "REVOKED"} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination page={page} totalPages={data.meta.total_pages} onPageChange={setPage} />
          </>
        )}
      </Card>

      <Modal open={isCreateOpen} title="New Organization" onClose={() => setIsCreateOpen(false)}>
        <form noValidate onSubmit={handleSubmit((values) => createMutation.mutate(values))} className="space-y-4">
          <Input label="Name" error={errors.name?.message} {...register("name")} />
          <Input label="Slug" hint="Lowercase letters, numbers, hyphens." error={errors.slug?.message} {...register("slug")} />
          <Input label="Website (optional)" error={errors.website?.message} {...register("website")} />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" isLoading={isSubmitting || createMutation.isPending}>
              Create
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
