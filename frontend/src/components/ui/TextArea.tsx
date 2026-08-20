import { forwardRef, type TextareaHTMLAttributes } from "react";
import clsx from "clsx";

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export const TextArea = forwardRef<HTMLTextAreaElement, TextAreaProps>(
  ({ className, label, error, id, ...props }, ref) => {
    const areaId = id ?? props.name;
    return (
      <div className="w-full">
        {label && (
          <label htmlFor={areaId} className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-ink-500">
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={areaId}
          className={clsx(
            "block w-full border bg-paper-50 px-3 py-2 text-sm text-ink-900",
            "placeholder:text-ink-300 focus:outline-none",
            error ? "border-seal-500" : "border-ink-900/20 focus:border-ink-900/40",
            className,
          )}
          aria-invalid={!!error}
          {...props}
        />
        {error && <p className="mt-1.5 text-sm text-seal-600">{error}</p>}
      </div>
    );
  },
);
TextArea.displayName = "TextArea";
