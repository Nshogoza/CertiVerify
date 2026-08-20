import { z } from "zod";

export const organizationFormSchema = z.object({
  name: z.string().min(1, "Organization name is required").max(255),
  slug: z
    .string()
    .min(1, "Slug is required")
    .max(255)
    .regex(/^[a-z0-9]+(?:-[a-z0-9]+)*$/, "Use lowercase letters, numbers, and hyphens only"),
  description: z.string().max(2000).optional().or(z.literal("")),
  website: z.string().max(500).optional().or(z.literal("")),
});
export type OrganizationFormValues = z.infer<typeof organizationFormSchema>;

export const staffInviteSchema = z.object({
  full_name: z.string().min(1, "Full name is required").max(255),
  email: z.string().min(1, "Email is required").email("Enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});
export type StaffInviteFormValues = z.infer<typeof staffInviteSchema>;
