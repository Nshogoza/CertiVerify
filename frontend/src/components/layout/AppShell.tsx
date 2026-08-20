import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import clsx from "clsx";

import { Wordmark } from "@/components/brand/Wordmark";
import { ColumnsIcon, InquiryIcon, LedgerIcon, MenuIcon, ScrollIcon, CloseIcon } from "@/components/brand/icons";
import { useAuth } from "@/context/AuthContext";
import type { ComponentType } from "react";

interface NavItem {
  label: string;
  to: string;
  icon: ComponentType<{ className?: string }>;
}

const NAV_BY_ROLE: Record<string, NavItem[]> = {
  ADMIN: [
    { label: "Dashboard", to: "/dashboard", icon: LedgerIcon },
    { label: "Organizations", to: "/organizations", icon: ColumnsIcon },
    { label: "Certificates", to: "/certificates", icon: ScrollIcon },
    { label: "Audit Logs", to: "/audit-logs", icon: InquiryIcon },
  ],
  ORGANIZATION: [
    { label: "Dashboard", to: "/dashboard", icon: LedgerIcon },
    { label: "Certificates", to: "/certificates", icon: ScrollIcon },
    { label: "Organization", to: "/organizations/mine", icon: ColumnsIcon },
  ],
  RECIPIENT: [{ label: "My Certificates", to: "/certificates", icon: ScrollIcon }],
};

function SidebarNav({ items, onNavigate }: { items: NavItem[]; onNavigate?: () => void }) {
  return (
    <nav className="flex flex-1 flex-col gap-1 px-3">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          onClick={onNavigate}
          className={({ isActive }) =>
            clsx(
              "group flex items-center gap-3 border-l-2 px-3 py-2.5 text-sm font-medium transition-colors",
              isActive
                ? "border-gold-400 bg-paper-50/[0.06] text-paper-50"
                : "border-transparent text-paper-300/70 hover:border-paper-300/30 hover:text-paper-50",
            )
          }
        >
          <item.icon className="h-4 w-4 shrink-0" />
          <span className="uppercase tracking-wide text-xs font-semibold">{item.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}

export function AppShell() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const navItems = user ? (NAV_BY_ROLE[user.role] ?? []) : [];

  return (
    <div className="min-h-screen bg-paper-50 lg:flex">
      {/* Mobile top bar */}
      <div className="flex items-center justify-between border-b-2 border-gold-500/60 bg-ink-900 px-4 py-3 lg:hidden">
        <Wordmark size="sm" dark />
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          className="text-paper-50"
          aria-label="Open navigation menu"
        >
          <MenuIcon className="h-6 w-6" />
        </button>
      </div>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-ink-900/50" onClick={() => setMobileOpen(false)} />
          <div className="relative flex h-full w-72 flex-col border-r-2 border-gold-500/60 bg-ink-900 py-5">
            <div className="flex items-center justify-between px-4">
              <Wordmark size="sm" dark />
              <button type="button" onClick={() => setMobileOpen(false)} className="text-paper-300" aria-label="Close menu">
                <CloseIcon className="h-5 w-5" />
              </button>
            </div>
            <div className="mt-8 flex-1">
              <SidebarNav items={navItems} onNavigate={() => setMobileOpen(false)} />
            </div>
            <UserFooter user={user} onLogout={() => void logout()} />
          </div>
        </div>
      )}

      {/* Desktop sidebar */}
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r-2 border-gold-500/60 bg-ink-900 py-6 lg:flex">
        <div className="px-4">
          <Wordmark size="sm" dark />
        </div>
        <div className="mt-10 flex-1">
          <SidebarNav items={navItems} />
        </div>
        <UserFooter user={user} onLogout={() => void logout()} />
      </aside>

      <main className="min-w-0 flex-1">
        <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-10 lg:py-10">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

function UserFooter({ user, onLogout }: { user: { full_name: string; role: string } | null; onLogout: () => void }) {
  return (
    <div className="mt-auto border-t border-paper-50/10 px-4 pt-4">
      <NavLink to="/profile" className="block font-mono text-xs text-paper-300/80 hover:text-paper-50">
        {user?.full_name}
      </NavLink>
      <p className="mt-0.5 font-mono text-[10px] uppercase tracking-widest text-paper-300/40">{user?.role}</p>
      <button
        type="button"
        onClick={onLogout}
        className="mt-3 text-xs font-semibold uppercase tracking-widest text-paper-300/70 hover:text-gold-400"
      >
        Log out
      </button>
    </div>
  );
}
