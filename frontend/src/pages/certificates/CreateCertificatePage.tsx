import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useNavigate, useSearchParams } from "react-router-dom";

import { certificatesApi } from "@/api/certificates";
import { getApiErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/TextArea";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { certificateFormSchema, type CertificateFormValues } from "@/schemas/certificate";

export default function CreateCertificatePage() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const organizationId = searchParams.get("organizationId") ?? user?.organization_id ?? "";
  const navigate = useNavigate();
  const { showToast } = useToast();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<CertificateFormValues>({ resolver: zodResolver(certificateFormSchema) });

  const mutation = useMutation({
    mutationFn: (values: CertificateFormValues) =>
      certificatesApi.create(organizationId, {
        ...values,
        description: values.description || undefined,
        expiry_date: values.expiry_date || undefined,
      }),
    onSuccess: (response) => {
      showToast("Certificate issued.");
      navigate(`/certificates/${response.data.data.id}`);
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  if (!organizationId) {
    return <p className="text-ink-500">No organization context found for issuing a certificate.</p>;
  }

  return (
    <div className="mx-auto max-w-xl">
      <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">New Entry</p>
      <h1 className="mt-1 font-display text-2xl font-semibold text-ink-900">Issue a Certificate</h1>
      <Card className="mt-6">
        <CardBody>
          <form noValidate onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-4">
            <Input label="Recipient name" error={errors.recipient_name?.message} {...register("recipient_name")} />
            <Input
              label="Recipient email"
              type="email"
              error={errors.recipient_email?.message}
              {...register("recipient_email")}
            />
            <Input label="Certificate title" error={errors.title?.message} {...register("title")} />
            <TextArea label="Description (optional)" rows={3} error={errors.description?.message} {...register("description")} />
            <div className="grid grid-cols-2 gap-4">
              <Input label="Issue date" type="date" error={errors.issue_date?.message} {...register("issue_date")} />
              <Input label="Expiry date (optional)" type="date" error={errors.expiry_date?.message} {...register("expiry_date")} />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => navigate(-1)}>
                Cancel
              </Button>
              <Button type="submit" isLoading={isSubmitting || mutation.isPending}>
                Issue Certificate
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
