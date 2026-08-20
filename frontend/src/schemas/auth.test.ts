import { describe, expect, it } from "vitest";

import { changePasswordSchema, loginSchema, registerSchema } from "./auth";

describe("loginSchema", () => {
  it("rejects an invalid email", () => {
    expect(loginSchema.safeParse({ email: "not-an-email", password: "x" }).success).toBe(false);
  });

  it("rejects an empty password", () => {
    expect(loginSchema.safeParse({ email: "a@example.com", password: "" }).success).toBe(false);
  });

  it("accepts valid credentials", () => {
    expect(loginSchema.safeParse({ email: "a@example.com", password: "x" }).success).toBe(true);
  });
});

describe("registerSchema", () => {
  it("rejects a password shorter than 8 characters", () => {
    const result = registerSchema.safeParse({ full_name: "A", email: "a@example.com", password: "short" });
    expect(result.success).toBe(false);
  });

  it("rejects a missing full name", () => {
    const result = registerSchema.safeParse({ full_name: "", email: "a@example.com", password: "longenough" });
    expect(result.success).toBe(false);
  });

  it("accepts a fully valid registration", () => {
    const result = registerSchema.safeParse({ full_name: "Jane Doe", email: "a@example.com", password: "longenough" });
    expect(result.success).toBe(true);
  });
});

describe("changePasswordSchema", () => {
  const base = { current_password: "current123", new_password: "newpassword1", confirm_password: "newpassword1" };

  it("accepts matching passwords", () => {
    expect(changePasswordSchema.safeParse(base).success).toBe(true);
  });

  it("rejects mismatched confirmation, attributed to confirm_password", () => {
    const result = changePasswordSchema.safeParse({ ...base, confirm_password: "somethingelse" });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].path).toEqual(["confirm_password"]);
    }
  });

  it("rejects a new password shorter than 8 characters", () => {
    const result = changePasswordSchema.safeParse({ ...base, new_password: "short", confirm_password: "short" });
    expect(result.success).toBe(false);
  });
});
