import { describe, expect, it } from "vitest";

import { organizationFormSchema, staffInviteSchema } from "./organization";

describe("organizationFormSchema", () => {
  it("accepts a valid organization", () => {
    expect(organizationFormSchema.safeParse({ name: "Acme University", slug: "acme-university" }).success).toBe(
      true,
    );
  });

  it("rejects an empty name", () => {
    expect(organizationFormSchema.safeParse({ name: "", slug: "acme" }).success).toBe(false);
  });

  it.each(["Acme", "acme_university", "acme university", "-acme", "acme-", "ACME"])(
    "rejects a malformed slug: %s",
    (slug) => {
      const result = organizationFormSchema.safeParse({ name: "Acme", slug });
      expect(result.success).toBe(false);
    },
  );

  it.each(["acme", "acme-university", "acme-university-2026"])("accepts a well-formed slug: %s", (slug) => {
    expect(organizationFormSchema.safeParse({ name: "Acme", slug }).success).toBe(true);
  });
});

describe("staffInviteSchema", () => {
  it("rejects an invalid email", () => {
    const result = staffInviteSchema.safeParse({ full_name: "Staff", email: "not-an-email", password: "longenough" });
    expect(result.success).toBe(false);
  });

  it("rejects a password shorter than 8 characters", () => {
    const result = staffInviteSchema.safeParse({ full_name: "Staff", email: "staff@example.com", password: "short" });
    expect(result.success).toBe(false);
  });

  it("accepts a fully valid invite", () => {
    const result = staffInviteSchema.safeParse({
      full_name: "Staff Member",
      email: "staff@example.com",
      password: "longenough",
    });
    expect(result.success).toBe(true);
  });
});
