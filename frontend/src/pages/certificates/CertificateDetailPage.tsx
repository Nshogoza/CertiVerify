import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useParams } from "react-router-dom";

import { certificatesApi } from "@/api/certificates";
import { getApiErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { FullPageSpinner } from "@/components/ui/Spinner";
import { Modal } from "@/components/ui/Modal";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { TextArea } from "@/components/ui/TextArea";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { revokeCertificateSchema, type RevokeCertificateFormValues } from "@/schemas/certificate";

export default function CertificateDetailPage() {
  const { certificateId = "" } = useParams();
  const { user } = useAuth();
  const { showToast } = useToast();
  const queryClient = useQueryClient();
  const [isRevokeOpen, setIsRevokeOpen] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);

  const { data: certificate, isLoading } = useQuery({
    queryKey: ["certificates", certificateId],
    queryFn: () => certificatesApi.get(certificateId).then((r) => r.data.data),
    enabled: !!certificateId,
  });

  const canManage =
    user?.role === "ADMIN" || (user?.role === "ORGANIZATION" && user.organization_id === certificate?.organization_id);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
    reset,
  } = useForm<RevokeCertificateFormValues>({ resolver: zodResolver(revokeCertificateSchema) });

  const revokeMutation = useMutation({
    mutationFn: (reason: string) => certificatesApi.revoke(certificateId, reason),
    onSuccess: () => {
      showToast("Certificate revoked.");
      setIsRevokeOpen(false);
      reset();
      void queryClient.invalidateQueries({ queryKey: ["certificates", certificateId] });
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  async function handleDownload() {
    setIsDownloading(true);
    try {
      const blob = await certificatesApi.downloadPdf(certificateId);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `certificate-${certificateId}.pdf`;
      link.click();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      showToast(getApiErrorMessage(error), "error");
    } finally {
      setIsDownloading(false);
    }
  }

  if (isLoading || !certificate) return <FullPageSpinner />;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Docket Entry</p>
          <h1 className="mt-1 font-display text-2xl font-semibold text-ink-900">{certificate.title}</h1>
        </div>
        <StatusBadge status={certificate.status} />
      </div>

      <Card>
        <CardBody className="space-y-3">
          <DetailRow label="Certificate ID" value={certificate.id} mono />
          <DetailRow label="Recipient" value={`${certificate.recipient_name} (${certificate.recipient_email})`} />
          <DetailRow label="Description" value={certificate.description ?? "—"} />
          <DetailRow label="Issue Date" value={certificate.issue_date} mono />
          <DetailRow label="Expiry Date" value={certificate.expiry_date ?? "No expiry"} mono />
        </CardBody>
      </Card>

      <div className="flex flex-wrap gap-3">
        <Button variant="secondary" onClick={() => void handleDownload()} isLoading={isDownloading}>
          Download PDF
        </Button>
        {canManage && certificate.status === "ACTIVE" && (
          <>
            <Link to={`/certificates/${certificate.id}/edit`}>
              <Button variant="secondary">Edit</Button>
            </Link>
            <Button variant="danger" onClick={() => setIsRevokeOpen(true)}>
              Revoke
            </Button>
          </>
        )}
      </div>

      <Modal open={isRevokeOpen} title="Revoke certificate" onClose={() => setIsRevokeOpen(false)}>
        <form noValidate onSubmit={handleSubmit((values) => revokeMutation.mutate(values.reason))} className="space-y-4">
          <p className="text-sm text-ink-500">
            This will immediately mark the certificate as revoked. Anyone verifying it will see the reason below.
          </p>
          <TextArea label="Reason" rows={3} error={errors.reason?.message} {...register("reason")} />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setIsRevokeOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="danger" isLoading={isSubmitting || revokeMutation.isPending}>
              Revoke Certificate
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

function DetailRow({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex justify-between gap-4 border-b border-ink-900/10 pb-3 text-sm last:border-0 last:pb-0">
      <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">{label}</span>
      <span className={mono ? "font-mono text-xs text-ink-700" : "font-medium text-ink-900"}>{value}</span>
    </div>
  );
}
