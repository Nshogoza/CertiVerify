/**
 * The CertiVerify mark: a wax-seal rosette, not a generic icon-font glyph.
 * Deliberately hand-drawn (SVG paths, not a checkmark-in-a-circle from an
 * icon library) so the brand has something specific to it.
 */
export function Seal({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 76" className={className} fill="none" aria-hidden="true">
      <path d="M20 44 L20 70 L32 61 L44 70 L44 44 Z" className="fill-seal-700" />
      <circle cx="32" cy="30" r="27" className="fill-seal-600" />
      <circle
        cx="32"
        cy="30"
        r="27"
        className="stroke-gold-400"
        strokeWidth="1.5"
        strokeDasharray="1.5 3.5"
        strokeLinecap="round"
      />
      <circle cx="32" cy="30" r="21" className="stroke-paper-50/70" strokeWidth="1" />
      <path
        d="M21 30.5 L28 37.5 L43 21"
        className="stroke-paper-50"
        strokeWidth="3.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
    </svg>
  );
}
