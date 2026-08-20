import { z } from "zod";

export const certificateFormSchema = z
  .object({
    recipient_name: z.string().min(1, "Recipient name is required").max(255),
    recipient_email: z.string().min(1, "Recipient email is required").email("Enter a valid email address"),
    title: z.string().min(1, "Certificate title is required").max(255),
    description: z.string().max(2000).optional().or(z.literal("")),
    issue_date: z.string().min(1, "Issue date is required"),
    expiry_date: z.string().optional().or(z.literal("")),
  })
  // Mirrors the backend's CertificateCreate model_validator — checked here too
  // so the mistake surfaces as an inline field error immediately, instead of
  // round-tripping to the server for a generic 422 first.
  .refine((data) => !data.expiry_date || data.expiry_date >= data.issue_date, {
    message: "Expiry date cannot be before the issue date",
    path: ["expiry_date"],
  });
export type CertificateFormValues = z.infer<typeof certificateFormSchema>;

export const revokeCertificateSchema = z.object({
  reason: z.string().min(1, "A revocation reason is required").max(2000),
});
export type RevokeCertificateFormValues = z.infer<typeof revokeCertificateSchema>;
