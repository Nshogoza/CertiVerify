import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useParams } from "react-router-dom";

import { organizationsApi } from "@/api/organizations";
import { getApiErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { FullPageSpinner } from "@/components/ui/Spinner";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/TextArea";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { organizationFormSchema, staffInviteSchema, type OrganizationFormValues, type StaffInviteFormValues } from "@/schemas/organization";

const orgUpdateSchema = organizationFormSchema.omit({ slug: true });
type OrgUpdateFormValues = Omit<OrganizationFormValues, "slug">;

export default function OrganizationDetailPage() {
  const { organizationId: routeParam = "" } = useParams();
  const { user } = useAuth();
  const { showToast } = useToast();
  const queryClient = useQueryClient();
  const organizationId = routeParam === "mine" ? user?.organization_id ?? "" : routeParam;

  const { data: organization, isLoading } = useQuery({
    queryKey: ["organizations", organizationId],
    queryFn: () => organizationsApi.get(organizationId).then((r) => r.data.data),
    enabled: !!organizationId,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<OrgUpdateFormValues>({ resolver: zodResolver(orgUpdateSchema) });

  useEffect(() => {
    if (organization) {
      reset({ name: organization.name, description: organization.description ?? "", website: organization.website ?? "" });
    }
  }, [organization, reset]);

  const updateMutation = useMutation({
    mutationFn: (values: OrgUpdateFormValues) =>
      organizationsApi.update(organizationId, { ...values, description: values.description || undefined, website: values.website || undefined }),
    onSuccess: () => {
      showToast("Organization updated.");
      void queryClient.invalidateQueries({ queryKey: ["organizations", organizationId] });
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  const {
    register: registerStaff,
    handleSubmit: handleStaffSubmit,
    reset: resetStaff,
    formState: { errors: staffErrors, isSubmitting: isStaffSubmitting },
  } = useForm<StaffInviteFormValues>({ resolver: zodResolver(staffInviteSchema) });

  const [staffSuccess, setStaffSuccess] = useState(false);

  const inviteMutation = useMutation({
    mutationFn: (values: StaffInviteFormValues) => organizationsApi.inviteStaff(organizationId, values),
    onSuccess: () => {
      showToast("Staff member invited.");
      setStaffSuccess(true);
      resetStaff();
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  if (!organizationId) return <p className="text-ink-500">No organization found.</p>;
  if (isLoading || !organization) return <FullPageSpinner />;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Charter · {organization.slug}</p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">{organization.name}</h1>
      </div>

      <Card>
        <CardHeader>
          <h2 className="font-display font-semibold text-ink-900">Organization Details</h2>
        </CardHeader>
        <CardBody>
          <form noValidate onSubmit={handleSubmit((values) => updateMutation.mutate(values))} className="space-y-4">
            <Input label="Name" error={errors.name?.message} {...register("name")} />
            <TextArea label="Description" rows={3} error={errors.description?.message} {...register("description")} />
            <Input label="Website" error={errors.website?.message} {...register("website")} />
            <div className="flex justify-end">
              <Button type="submit" isLoading={isSubmitting || updateMutation.isPending}>
                Save Changes
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>

      <Card>
        <CardHeader>
          <h2 className="font-display font-semibold text-ink-900">Invite Staff Member</h2>
        </CardHeader>
        <CardBody>
          <form noValidate onSubmit={handleStaffSubmit((values) => inviteMutation.mutate(values))} className="space-y-4">
            <Input label="Full name" error={staffErrors.full_name?.message} {...registerStaff("full_name")} />
            <Input label="Email" type="email" error={staffErrors.email?.message} {...registerStaff("email")} />
            <Input
              label="Temporary password"
              type="password"
              hint="At least 8 characters. Share this with the new staff member securely."
              error={staffErrors.password?.message}
              {...registerStaff("password")}
            />
            {staffSuccess && <p className="text-sm text-forest-500">Staff member invited successfully.</p>}
            <div className="flex justify-end">
              <Button type="submit" isLoading={isStaffSubmitting || inviteMutation.isPending}>
                Invite
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
