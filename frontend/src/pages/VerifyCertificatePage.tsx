import { useQuery } from "@tanstack/react-query";
import type { CSSProperties } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import clsx from "clsx";

import { publicApi } from "@/api/public";
import { Wordmark } from "@/components/brand/Wordmark";
import { Spinner } from "@/components/ui/Spinner";

const STAMP: Record<string, { text: string; classes: string; rotate: number }> = {
  VALID: { text: "Authentic", classes: "border-forest-500 text-forest-500", rotate: -6 },
  REVOKED: { text: "Revoked", classes: "border-seal-600 text-seal-600", rotate: 3 },
  EXPIRED: { text: "Expired", classes: "border-gold-500 text-gold-600", rotate: -3 },
  INVALID: { text: "Unverified", classes: "border-ink-500 text-ink-500", rotate: 6 },
};

export default function VerifyCertificatePage() {
  const { certificateId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";

  const { data, isLoading, isError } = useQuery({
    queryKey: ["verify", certificateId, token],
    queryFn: () => publicApi.verify(certificateId, token).then((r) => r.data.data),
    enabled: !!certificateId,
    retry: false,
  });

  const stamp = data ? (STAMP[data.result] ?? STAMP.INVALID) : null;

  return (
    <div className="flex min-h-screen flex-col items-center bg-paper-50 px-4 py-16">
      <Link to="/" className="mb-10">
        <Wordmark />
      </Link>

      <div className="relative w-full max-w-lg">
        <div className="absolute -inset-3 border border-ink-900/10" aria-hidden="true" />
        <div className="relative border-2 border-ink-900 bg-paper-100 p-8 shadow-stamp">
          {isLoading && (
            <div className="flex justify-center py-10">
              <Spinner />
            </div>
          )}

          {!isLoading && (isError || !token) && (
            <p className="py-6 text-center text-sm text-ink-500">
              This verification link is missing required information and cannot be checked.
            </p>
          )}

          {!isLoading && data && stamp && (
            <div className="relative border border-ink-900/30 p-6">
              <div
                className={clsx(
                  "animate-stamp-in pointer-events-none absolute right-4 top-4 border-[3px] px-3 py-1 font-display text-sm font-bold uppercase tracking-[0.2em]",
                  stamp.classes,
                )}
                style={{ boxShadow: "inset 0 0 0 1.5px currentColor", "--stamp-rotate": `${stamp.rotate}deg` } as CSSProperties}
              >
                {stamp.text}
              </div>

              <p className="pr-24 text-center font-mono text-[10px] uppercase tracking-[0.3em] text-ink-500 sm:pr-0 sm:text-left">
                Certificate Record
              </p>
              <div className="mt-4 h-px w-16 bg-ink-900/30" />

              {data.result !== "INVALID" ? (
                <dl className="mt-6 space-y-3 text-sm">
                  <Row label="Recipient" value={data.recipient_name} large />
                  <Row label="Certificate" value={data.certificate_title} />
                  <Row label="Issuing Organization" value={data.organization_name} />
                  <Row label="Issue Date" value={data.issue_date} mono />
                  {data.expiry_date && <Row label="Expiry Date" value={data.expiry_date} mono />}
                  {data.revocation_reason && (
                    <div className="rule-perforated pt-3">
                      <dt className="text-xs font-semibold uppercase tracking-wider text-seal-600">
                        Revocation Reason
                      </dt>
                      <dd className="mt-1 text-ink-900">{data.revocation_reason}</dd>
                    </div>
                  )}
                  <div className="rule-perforated pt-3 font-mono text-[10px] text-ink-500">
                    Certificate ID: {certificateId}
                  </div>
                </dl>
              ) : (
                <p className="mt-8 py-4 text-center text-sm text-ink-500">
                  No record matches this certificate ID and token combination. If you believe this is an error,
                  contact the issuing organization directly.
                </p>
              )}
            </div>
          )}
        </div>
      </div>

      <p className="mt-8 max-w-md text-center text-xs text-ink-500">
        Every inspection of this record is logged for the issuing organization's audit trail.
      </p>
    </div>
  );
}

function Row({ label, value, mono, large }: { label: string; value: string | null; mono?: boolean; large?: boolean }) {
  if (!value) return null;
  return (
    <div className="flex items-baseline justify-between gap-4">
      <dt className="text-xs font-semibold uppercase tracking-wider text-ink-500">{label}</dt>
      <dd
        className={clsx(
          "text-right text-ink-900",
          mono && "font-mono text-xs",
          large && "font-display text-lg font-semibold",
        )}
      >
        {value}
      </dd>
    </div>
  );
}
