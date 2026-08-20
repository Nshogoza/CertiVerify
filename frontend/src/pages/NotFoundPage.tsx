import { Link } from "react-router-dom";

import { Button } from "@/components/ui/Button";

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-paper-50 px-4 text-center">
      <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">No Such Record</p>
      <h1 className="font-display text-4xl font-semibold text-ink-900">404</h1>
      <p className="max-w-sm text-ink-500">
        The page you're looking for isn't in the register. It may have been moved, or never existed.
      </p>
      <Link to="/">
        <Button>Return home</Button>
      </Link>
    </div>
  );
}
