import clsx from "clsx";

import type { CertificateStatus, VerificationResult } from "@/types/domain";

const STYLES: Record<string, string> = {
  ACTIVE: "border-forest-500 text-forest-500 -rotate-2",
  VALID: "border-forest-500 text-forest-500 -rotate-2",
  REVOKED: "border-seal-600 text-seal-600 rotate-1",
  EXPIRED: "border-gold-500 text-gold-600 -rotate-1",
  INVALID: "border-ink-500 text-ink-500 rotate-2",
};

/**
 * Rendered as an ink stamp — a rotated, double-ruled mark with tracked-out
 * small caps — rather than the ubiquitous soft pill badge. Fits a platform
 * whose whole premise is "does this look like a real official mark."
 */
export function StatusBadge({ status }: { status: CertificateStatus | VerificationResult }) {
  return (
    <span
      className={clsx(
        "inline-block border-2 px-2.5 py-1 font-display text-xs font-semibold uppercase tracking-[0.15em]",
        STYLES[status] ?? STYLES.INVALID,
      )}
      style={{ boxShadow: "inset 0 0 0 1px currentColor" }}
    >
      {status}
    </span>
  );
}
