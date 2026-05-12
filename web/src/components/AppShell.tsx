"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { CommandPalette, type Command } from "@/components/CommandPalette";
import { THEME_COOKIE, type Theme } from "@/lib/theme";

type NavItem = {
  href: string;
  label: string;
  icon: string;
};

type NavSection = {
  heading: string | null;
  items: NavItem[];
};

const NAV: NavSection[] = [
  {
    heading: null,
    items: [
      { href: "/", label: "Home", icon: "◎" },
      { href: "/apps", label: "Apps", icon: "▦" },
      { href: "/runs", label: "Runs", icon: "◷" },
      { href: "/reviews", label: "Reviews", icon: "✓" },
    ],
  },
  {
    heading: "Build",
    items: [
      { href: "/prds", label: "PRDs", icon: "✎" },
      { href: "/workflows", label: "Workflows", icon: "⇄" },
      { href: "/data", label: "Data sources", icon: "◱" },
    ],
  },
  {
    heading: "Observe",
    items: [
      { href: "/usage", label: "Usage & cost", icon: "∑" },
      { href: "/anomalies", label: "Anomalies", icon: "!" },
    ],
  },
  {
    heading: "Admin",
    items: [
      { href: "/settings/models", label: "Models", icon: "◆" },
      { href: "/settings/team", label: "Team", icon: "◉" },
      { href: "/settings/subscription", label: "Subscription", icon: "$" },
    ],
  },
];

function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

function NavLink({
  item,
  active,
  collapsed,
}: {
  item: NavItem;
  active: boolean;
  collapsed: boolean;
}) {
  return (
    <Link
      href={item.href}
      title={collapsed ? item.label : undefined}
      className={
        "group relative flex items-center gap-3 rounded-md px-2 py-1.5 text-sm transition-colors " +
        (active
          ? "bg-surface-2 text-ink"
          : "text-ink-dim hover:bg-surface-2 hover:text-ink")
      }
    >
      <span
        className={
          "pointer-events-none absolute left-0 top-1/2 h-4 -translate-y-1/2 rounded-r-full bg-accent transition-all " +
          (active ? "w-[3px]" : "w-0")
        }
      />
      <span
        className={
          "flex h-6 w-6 shrink-0 items-center justify-center text-[13px] " +
          (active ? "text-accent" : "text-ink-faint group-hover:text-ink-dim")
        }
      >
        {item.icon}
      </span>
      {!collapsed && <span className="truncate">{item.label}</span>}
    </Link>
  );
}

function Sidebar({
  pathname,
  collapsed,
  onToggle,
}: {
  pathname: string;
  collapsed: boolean;
  onToggle: () => void;
}) {
  return (
    <aside
      className={
        "flex h-screen flex-col border-r border-hairline bg-surface transition-[width] duration-200 " +
        (collapsed ? "w-[56px]" : "w-[216px]")
      }
    >
      <div className="flex h-12 items-center justify-between border-b border-hairline px-3">
        <Link href="/" className="flex items-center gap-2">
          <span className="relative inline-block h-6 w-6 overflow-hidden rounded-md bg-gradient-to-br from-accent via-accent-strong to-fuchsia-500 shadow-[0_0_20px_-4px_rgba(167,139,250,0.6)]">
            <span className="absolute inset-[2px] rounded-[4px] bg-canvas/40" />
          </span>
          {!collapsed && (
            <span className="text-[13px] font-semibold tracking-tight">
              MATRIX
            </span>
          )}
        </Link>
        <button
          onClick={onToggle}
          className="rounded p-1 text-ink-faint hover:bg-surface-2 hover:text-ink-dim"
          title={collapsed ? "Expand" : "Collapse"}
        >
          <span className="block text-xs">{collapsed ? "›" : "‹"}</span>
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto overflow-x-hidden px-2 py-3">
        {NAV.map((section, idx) => (
          <div key={idx} className={idx > 0 ? "mt-5" : undefined}>
            {section.heading && !collapsed && (
              <div className="mb-1 px-2 text-[10px] font-medium uppercase tracking-[0.1em] text-ink-faint">
                {section.heading}
              </div>
            )}
            {section.heading && collapsed && idx > 0 && (
              <div className="mx-2 mb-1 h-px bg-hairline" />
            )}
            <div className="space-y-0.5">
              {section.items.map((item) => (
                <NavLink
                  key={item.href}
                  item={item}
                  active={isActive(pathname, item.href)}
                  collapsed={collapsed}
                />
              ))}
            </div>
          </div>
        ))}
      </nav>

      {!collapsed && (
        <div className="border-t border-hairline px-4 py-3 text-[10px] text-ink-faint">
          powered by DAX Studio
        </div>
      )}
    </aside>
  );
}

function ThemeToggle({
  theme,
  onToggle,
}: {
  theme: Theme;
  onToggle: () => void;
}) {
  const isDark = theme === "dark";
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
      title={isDark ? "Light mode" : "Dark mode"}
      className="flex h-8 w-8 items-center justify-center rounded-md border border-hairline bg-surface text-[13px] text-ink-dim transition-colors hover:border-hairline-strong hover:text-ink"
    >
      <span aria-hidden>{isDark ? "☀" : "☾"}</span>
    </button>
  );
}

function Topbar({
  theme,
  onToggleTheme,
  onOpenPalette,
}: {
  theme: Theme;
  onToggleTheme: () => void;
  onOpenPalette: () => void;
}) {
  const { data: me } = useQuery({
    queryKey: ["me"],
    queryFn: api.me,
    retry: false,
  });

  async function handleLogout() {
    try {
      await api.logout();
    } finally {
      window.location.href = "/login";
    }
  }

  const initial = me?.user.email?.[0]?.toUpperCase() ?? "·";

  return (
    <header className="flex h-12 items-center justify-between border-b border-hairline bg-canvas/80 px-5 backdrop-blur">
      <div className="flex items-center gap-2 text-xs text-ink-dim">
        {me && (
          <>
            <span className="rounded-md bg-surface-2 px-2 py-0.5 font-medium text-ink">
              {me.tenant.name}
            </span>
            <span className="rounded-md border border-hairline px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-ink-faint">
              {me.subscription.tier}
            </span>
          </>
        )}
      </div>
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenPalette}
          className="flex h-8 w-80 items-center gap-2 rounded-md border border-hairline bg-surface px-3 text-left text-xs text-ink-faint transition-colors hover:border-hairline-strong"
        >
          <span>◎</span>
          <span className="flex-1">Search or jump to…</span>
          <kbd className="rounded border border-hairline px-1.5 py-0.5 font-mono text-[10px]">
            ⌘K
          </kbd>
        </button>
        <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        {me ? (
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-accent to-accent-strong text-[11px] font-medium text-canvas">
              {initial}
            </div>
            <button
              onClick={handleLogout}
              className="rounded-md border border-hairline px-2 py-1 text-[11px] text-ink-dim hover:border-hairline-strong hover:text-ink"
            >
              Sign out
            </button>
          </div>
        ) : (
          <Link
            href="/login"
            className="rounded-md bg-accent px-3 py-1 text-[11px] font-medium text-canvas hover:bg-accent-strong"
          >
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}

export function AppShell({
  children,
  initialTheme,
}: {
  children: React.ReactNode;
  initialTheme: Theme;
}) {
  const pathname = usePathname() ?? "/";
  const [collapsed, setCollapsed] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [theme, setTheme] = useState<Theme>(initialTheme);

  function toggleTheme() {
    const next: Theme = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.dataset.theme = next;
    // One-year, same-site cookie — readable by the server layout on reload.
    document.cookie = `${THEME_COOKIE}=${next}; path=/; max-age=${60 * 60 * 24 * 365}; samesite=lax`;
  }

  // Global ⌘K / ctrl-K.
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((open) => !open);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const commands = useMemo<Command[]>(
    () => [
      ...NAV.flatMap((section) =>
        section.items.map<Command>((item) => ({
          id: `nav:${item.href}`,
          label: item.label,
          group: section.heading ?? "Navigate",
          href: item.href,
        })),
      ),
      {
        id: "action:new-app",
        label: "Create new app",
        group: "Actions",
        href: "/apps",
        shortcut: "N",
      },
    ],
    [],
  );

  if (pathname.startsWith("/login")) {
    return <>{children}</>;
  }

  return (
    <div className="flex h-screen bg-canvas text-ink">
      <Sidebar
        pathname={pathname}
        collapsed={collapsed}
        onToggle={() => setCollapsed((value) => !value)}
      />
      <div className="flex flex-1 flex-col">
        <Topbar
          theme={theme}
          onToggleTheme={toggleTheme}
          onOpenPalette={() => setPaletteOpen(true)}
        />
        <main className="canvas-grid flex-1 overflow-y-auto">
          <div className="mx-auto max-w-6xl px-8 py-8">{children}</div>
        </main>
      </div>
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        commands={commands}
      />
    </div>
  );
}
