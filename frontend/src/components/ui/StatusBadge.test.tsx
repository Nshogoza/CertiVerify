import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusBadge } from "./StatusBadge";

describe("StatusBadge", () => {
  it.each([
    ["ACTIVE", "text-forest-500"],
    ["VALID", "text-forest-500"],
    ["REVOKED", "text-seal-600"],
    ["EXPIRED", "text-gold-600"],
    ["INVALID", "text-ink-500"],
  ] as const)("renders %s with the expected tone", (status, expectedClass) => {
    render(<StatusBadge status={status} />);
    const badge = screen.getByText(status);
    expect(badge.className).toContain(expectedClass);
  });
});
