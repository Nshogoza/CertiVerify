import type { ReactNode } from "react";

interface ModalProps {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
}

export function Modal({ open, title, children, onClose }: ModalProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink-900/40 px-4" role="dialog" aria-modal="true">
      <div className="w-full max-w-md border border-ink-900/20 bg-paper-50 p-6 shadow-xl">
        <div className="flex items-start justify-between border-b border-ink-900/15 pb-3">
          <h2 className="font-display text-lg font-semibold text-ink-900">{title}</h2>
          <button type="button" onClick={onClose} className="text-ink-500 hover:text-seal-600" aria-label="Close">
            ✕
          </button>
        </div>
        <div className="mt-4">{children}</div>
      </div>
    </div>
  );
}
