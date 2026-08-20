import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useNavigate, useParams } from "react-router-dom";
import { z } from "zod";

import { certificatesApi } from "@/api/certificates";
import { getApiErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { FullPageSpinner } from "@/components/ui/Spinner";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/TextArea";
import { useToast } from "@/context/ToastContext";
import type { Certificate } from "@/types/domain";

// A function, not a module-level constant — the "expiry can't be before
// issue" rule needs the certificate's own (immutable, not part of this form)
// issue_date, which isn't known until the certificate has loaded. Mirrors
// the same invariant enforced server-side in CertificateService.update().
function buildEditSchema(issueDate: string) {
  return z.object({
    title: z.string().min(1, "Title is required").max(255),
    description: z.string().max(2000).optional().or(z.literal("")),
    expiry_date: z
      .string()
      .optional()
      .or(z.literal(""))
      .refine((value) => !value || value >= issueDate, {
        message: `Expiry date cannot be before the issue date (${issueDate})`,
      }),
  });
}
type EditFormValues = z.infer<ReturnType<typeof buildEditSchema>>;

export default function EditCertificatePage() {
  const { certificateId = "" } = useParams();

  const { data: certificate, isLoading } = useQuery({
    queryKey: ["certificates", certificateId],
    queryFn: () => certificatesApi.get(certificateId).then((r) => r.data.data),
    enabled: !!certificateId,
  });

  if (isLoading || !certificate) return <FullPageSpinner />;

  return <EditCertificateForm certificateId={certificateId} certificate={certificate} />;
}

function EditCertificateForm({ certificateId, certificate }: { certificateId: string; certificate: Certificate }) {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<EditFormValues>({
    resolver: zodResolver(buildEditSchema(certificate.issue_date)),
    defaultValues: {
      title: certificate.title,
      description: certificate.description ?? "",
      expiry_date: certificate.expiry_date ?? "",
    },
  });

  const mutation = useMutation({
    mutationFn: (values: EditFormValues) =>
      certificatesApi.update(certificateId, {
        title: values.title,
        description: values.description || undefined,
        expiry_date: values.expiry_date || undefined,
      }),
    onSuccess: () => {
      showToast("Certificate updated.");
      navigate(`/certificates/${certificateId}`);
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  return (
    <div className="mx-auto max-w-xl">
      <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Amend Entry</p>
      <h1 className="mt-1 font-display text-2xl font-semibold text-ink-900">Edit Certificate</h1>
      <Card className="mt-6">
        <CardBody>
          <form noValidate onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-4">
            <Input label="Certificate title" error={errors.title?.message} {...register("title")} />
            <TextArea label="Description" rows={3} error={errors.description?.message} {...register("description")} />
            <Input
              label="Expiry date"
              type="date"
              hint={`Issued ${certificate.issue_date} — expiry can't be earlier than this.`}
              error={errors.expiry_date?.message}
              {...register("expiry_date")}
            />

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => navigate(-1)}>
                Cancel
              </Button>
              <Button type="submit" isLoading={isSubmitting || mutation.isPending}>
                Save Changes
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
