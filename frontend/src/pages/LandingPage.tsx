import { type FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { Seal } from "@/components/brand/Seal";
import { Wordmark } from "@/components/brand/Wordmark";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";

const EXHIBITS = [
  {
    mark: "I",
    title: "Issue",
    body: "An organization records a certificate — recipient, title, dates — and it's sealed with a unique ID and verification token the moment it's created.",
  },
  {
    mark: "II",
    title: "Inspect",
    body: "Anyone scans the QR code or opens the verification link. No account, no login — the record either checks out or it doesn't.",
  },
  {
    mark: "III",
    title: "Revoke",
    body: "If a certificate needs to be struck from the record, the organization revokes it with a reason. Every future inspection sees that immediately.",
  },
];

export default function LandingPage() {
  const navigate = useNavigate();
  const [certificateId, setCertificateId] = useState("");

  function handleQuickVerify(event: FormEvent) {
    event.preventDefault();
    const trimmed = certificateId.trim();
    if (trimmed) navigate(`/verify/${trimmed}`);
  }

  return (
    <div className="min-h-screen bg-paper-50">
      <header className="border-b-2 border-gold-500/60 bg-ink-900">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Wordmark size="sm" dark />
          <div className="flex items-center gap-6 text-xs font-semibold uppercase tracking-widest">
            <Link to="/login" className="text-paper-300/70 hover:text-paper-50">
              Log in
            </Link>
            <Link to="/register">
              <Button size="sm">Sign up</Button>
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto grid max-w-7xl grid-cols-1 gap-16 px-4 py-20 sm:px-6 lg:grid-cols-2 lg:px-8 lg:py-28">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Est. for the record</p>
          <h1 className="mt-4 font-display text-5xl font-semibold leading-[1.05] tracking-tight text-ink-900">
            A record of authenticity, not another login screen.
          </h1>
          <p className="mt-6 max-w-md text-base leading-relaxed text-ink-700">
            CertiVerify issues digital certificates that carry their own proof. No portal to trust, no account to
            create — scan the seal, and the record speaks for itself.
          </p>

          <form noValidate onSubmit={handleQuickVerify} className="mt-10 max-w-md">
            <label htmlFor="quick-verify" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-ink-500">
              Have a certificate ID?
            </label>
            <div className="flex gap-2">
              <Input
                id="quick-verify"
                aria-label="Certificate ID"
                placeholder="e.g. a86db714-a4bd-4556-b719-…"
                value={certificateId}
                onChange={(e) => setCertificateId(e.target.value)}
                className="font-mono"
              />
              <Button type="submit">Inspect</Button>
            </div>
          </form>
        </div>

        <div className="flex items-center justify-center">
          <CertificateExhibit />
        </div>
      </section>

      <section className="border-t-2 border-ink-900 bg-ink-900">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-10 md:grid-cols-3">
            {EXHIBITS.map((exhibit, i) => (
              <div key={exhibit.title} className={exhibitDividerClass(i)}>
                <span className="font-display text-sm text-gold-400">Exhibit {exhibit.mark}</span>
                <h3 className="mt-2 font-display text-xl font-semibold text-paper-50">{exhibit.title}</h3>
                <p className="mt-3 text-sm leading-relaxed text-paper-300/80">{exhibit.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="bg-ink-900 py-6">
        <p className="text-center font-mono text-xs text-paper-300/50">
          CertiVerify — secure digital certificate issuance &amp; verification
        </p>
      </footer>
    </div>
  );
}

function exhibitDividerClass(index: number): string {
  return index === 0 ? "" : "border-t border-paper-50/10 pt-10 md:border-t-0 md:border-l md:pl-10 md:pt-0";
}

/** A hand-drawn certificate mock — the hero visual, built entirely from
 * SVG/CSS rather than a stock illustration, so it actually represents the
 * product instead of decorating around it. */
function CertificateExhibit() {
  return (
    <div className="relative -rotate-2">
      <div className="absolute -inset-3 border border-ink-900/10" />
      <div className="relative w-full max-w-sm border-2 border-ink-900 bg-paper-100 p-8 shadow-stamp">
        <div className="border border-ink-900/30 p-6">
          <p className="text-center font-mono text-[10px] uppercase tracking-[0.3em] text-ink-500">
            Certificate of Completion
          </p>
          <div className="mx-auto mt-4 h-px w-16 bg-ink-900/30" />
          <p className="mt-5 text-center font-display text-lg font-semibold text-ink-900">Jane A. Doe</p>
          <p className="mt-1 text-center text-xs text-ink-500">has completed</p>
          <p className="mt-1 text-center font-display text-base text-ink-700">Advanced Python Engineering</p>

          <div className="mt-6 flex items-end justify-between">
            <div>
              <p className="font-mono text-[10px] text-ink-500">ID a86db714…</p>
              <p className="font-mono text-[10px] text-ink-500">Issued 2026-01-01</p>
            </div>
            <Seal className="h-12 w-12 rotate-6" />
          </div>
        </div>
      </div>
    </div>
  );
}
