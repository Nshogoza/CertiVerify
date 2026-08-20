import clsx from "clsx";

import { Seal } from "./Seal";

export function Wordmark({ size = "md", dark = false }: { size?: "sm" | "md" | "lg"; dark?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2">
      <Seal className={size === "lg" ? "h-9 w-9" : size === "sm" ? "h-6 w-6" : "h-7 w-7"} />
      <span
        className={clsx(
          "font-display font-semibold tracking-tight",
          size === "lg" ? "text-2xl" : size === "sm" ? "text-base" : "text-lg",
          dark ? "text-paper-50" : "text-ink-900",
        )}
      >
        Certi<span className="text-seal-600">Verify</span>
      </span>
    </span>
  );
}
