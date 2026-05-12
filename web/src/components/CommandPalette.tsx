"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

export type Command = {
  id: string;
  label: string;
  group: string;
  href?: string;
  action?: () => void;
  shortcut?: string;
};

export function CommandPalette({
  open,
  onClose,
  commands,
}: {
  open: boolean;
  onClose: () => void;
  commands: Command[];
}) {
  const router = useRouter();
  const [q, setQ] = useState("");
  const [cursor, setCursor] = useState(0);

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    if (!needle) return commands;
    return commands.filter(
      (c) =>
        c.label.toLowerCase().includes(needle) ||
        c.group.toLowerCase().includes(needle),
    );
  }, [q, commands]);

  useEffect(() => {
    if (open) {
      setQ("");
      setCursor(0);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setCursor((c) => Math.min(c + 1, filtered.length - 1));
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        setCursor((c) => Math.max(c - 1, 0));
      }
      if (event.key === "Enter") {
        const target = filtered[cursor];
        if (!target) return;
        if (target.href) router.push(target.href);
        target.action?.();
        onClose();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, filtered, cursor, onClose, router]);

  if (!open) return null;

  const byGroup = filtered.reduce<Record<string, Command[]>>((acc, cmd) => {
    (acc[cmd.group] ??= []).push(cmd);
    return acc;
  }, {});

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 pt-[12vh] backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        onClick={(event) => event.stopPropagation()}
        className="w-full max-w-xl overflow-hidden rounded-xl border border-hairline bg-surface shadow-glass"
      >
        <div className="flex items-center gap-3 border-b border-hairline px-4 py-3">
          <span className="text-ink-faint">⌘</span>
          <input
            autoFocus
            value={q}
            onChange={(event) => {
              setQ(event.target.value);
              setCursor(0);
            }}
            placeholder="Search apps, runs, settings…"
            className="flex-1 bg-transparent text-sm text-ink placeholder:text-ink-faint focus:outline-none"
          />
          <kbd className="rounded border border-hairline px-1.5 py-0.5 text-[10px] text-ink-faint">
            esc
          </kbd>
        </div>
        <div className="max-h-80 overflow-y-auto py-2">
          {filtered.length === 0 && (
            <div className="px-4 py-6 text-center text-sm text-ink-faint">
              No matches
            </div>
          )}
          {Object.entries(byGroup).map(([group, items]) => (
            <div key={group} className="px-2 pb-2">
              <div className="px-2 pb-1 pt-2 text-[10px] font-medium uppercase tracking-wider text-ink-faint">
                {group}
              </div>
              {items.map((cmd) => {
                const index = filtered.indexOf(cmd);
                const active = index === cursor;
                const row = (
                  <div
                    onMouseEnter={() => setCursor(index)}
                    className={
                      "flex items-center justify-between rounded-md px-2 py-1.5 text-sm transition-colors " +
                      (active
                        ? "bg-accent-strong/15 text-ink"
                        : "text-ink-dim hover:bg-surface-2")
                    }
                  >
                    <span>{cmd.label}</span>
                    {cmd.shortcut && (
                      <span className="font-mono text-[10px] text-ink-faint">
                        {cmd.shortcut}
                      </span>
                    )}
                  </div>
                );
                return cmd.href ? (
                  <Link
                    key={cmd.id}
                    href={cmd.href}
                    onClick={onClose}
                    className="block"
                  >
                    {row}
                  </Link>
                ) : (
                  <button
                    key={cmd.id}
                    type="button"
                    onClick={() => {
                      cmd.action?.();
                      onClose();
                    }}
                    className="block w-full text-left"
                  >
                    {row}
                  </button>
                );
              })}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
