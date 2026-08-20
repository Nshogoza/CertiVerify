import { describe, expect, it } from "vitest";

import { certificateFormSchema, revokeCertificateSchema } from "./certificate";

const validCertificate = {
  recipient_name: "Jane Doe",
  recipient_email: "jane@example.com",
  title: "Advanced Python Engineering",
  description: "",
  issue_date: "2026-01-01",
  expiry_date: "",
};

describe("certificateFormSchema", () => {
  it("accepts a fully valid certificate", () => {
    expect(certificateFormSchema.safeParse(validCertificate).success).toBe(true);
  });

  it("rejects a missing recipient name", () => {
    const result = certificateFormSchema.safeParse({ ...validCertificate, recipient_name: "" });
    expect(result.success).toBe(false);
  });

  it("rejects an invalid recipient email", () => {
    const result = certificateFormSchema.safeParse({ ...validCertificate, recipient_email: "not-an-email" });
    expect(result.success).toBe(false);
  });

  it("rejects a missing certificate title", () => {
    const result = certificateFormSchema.safeParse({ ...validCertificate, title: "" });
    expect(result.success).toBe(false);
  });

  it("rejects a missing issue date", () => {
    const result = certificateFormSchema.safeParse({ ...validCertificate, issue_date: "" });
    expect(result.success).toBe(false);
  });

  it("accepts an expiry date on or after the issue date", () => {
    expect(
      certificateFormSchema.safeParse({ ...validCertificate, issue_date: "2026-01-01", expiry_date: "2026-01-01" })
        .success,
    ).toBe(true);
    expect(
      certificateFormSchema.safeParse({ ...validCertificate, issue_date: "2026-01-01", expiry_date: "2027-01-01" })
        .success,
    ).toBe(true);
  });

  it("rejects an expiry date before the issue date — mirrors the backend's model_validator", () => {
    const result = certificateFormSchema.safeParse({
      ...validCertificate,
      issue_date: "2026-06-01",
      expiry_date: "2026-01-01",
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].path).toEqual(["expiry_date"]);
    }
  });

  it("allows omitting expiry_date entirely", () => {
    const { expiry_date: _expiryDate, ...withoutExpiry } = validCertificate;
    expect(certificateFormSchema.safeParse(withoutExpiry).success).toBe(true);
  });
});

describe("revokeCertificateSchema", () => {
  it("requires a non-empty reason", () => {
    expect(revokeCertificateSchema.safeParse({ reason: "" }).success).toBe(false);
    expect(revokeCertificateSchema.safeParse({ reason: "Issued in error" }).success).toBe(true);
  });
});
