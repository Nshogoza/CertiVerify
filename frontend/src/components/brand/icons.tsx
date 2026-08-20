/**
 * A small set of hand-drawn monoline glyphs for the app's own navigation —
 * deliberately not pulled from an icon library, so they read as specific to
 * this product (a ledger book, a chartered building, a ribboned scroll, a
 * magnifying glass over a page) rather than generic dashboard iconography.
 */
type IconProps = { className?: string };

export function LedgerIcon({ className = "h-5 w-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className}>
      <path d="M5 4h11a2 2 0 0 1 2 2v13a1 1 0 0 1-1.5.87L14 18l-2.5 1.87L9 18l-2.5 1.87A1 1 0 0 1 5 19V4Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M8.5 8.5h6M8.5 12h6M8.5 15h3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function ColumnsIcon({ className = "h-5 w-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className}>
      <path d="M4 20h16M5 20V10M9 20V10M15 20V10M19 20V10M3 10l9-5 9 5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ScrollIcon({ className = "h-5 w-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className}>
      <path d="M7 3.5a2 2 0 0 0-2 2V19a2 2 0 0 0 2 2M7 3.5a2 2 0 0 1 2 2v13a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2v-2h-2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M17 17.5V6a2 2 0 0 0-2-2H9" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M10.5 8h4M10.5 11h4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function InquiryIcon({ className = "h-5 w-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className}>
      <rect x="5" y="3.5" width="11" height="15" rx="1" stroke="currentColor" strokeWidth="1.5" />
      <path d="M8 8h5M8 11h5M8 14h3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="16.5" cy="16.5" r="3" stroke="currentColor" strokeWidth="1.5" />
      <path d="M18.7 18.7 21 21" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function MenuIcon({ className = "h-5 w-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className}>
      <path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function CloseIcon({ className = "h-5 w-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className}>
      <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}
