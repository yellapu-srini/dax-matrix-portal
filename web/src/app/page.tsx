"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

export default function Home() {
  const { data: me } = useQuery({
    queryKey: ["me"],
    queryFn: api.me,
    retry: false,
  });
  const { data: apps } = useQuery({
    queryKey: ["apps"],
    queryFn: api.listApps,
    enabled: !!me,
  });

  return (
    <div className="space-y-8">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight text-ink">
            Welcome back
          </h1>
          <p className="mt-1 text-sm text-ink-dim">
            Ship production services from a PRD through the 11-agent pipeline.
          </p>
        </div>
        <Link
          href="/apps"
          className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-canvas transition-colors hover:bg-accent-strong"
        >
          + New app
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <StatCard
          label="Apps"
          value={apps?.length ?? "—"}
          hint={me ? `${me.subscription.apps_limit} allowed` : ""}
          accent="violet"
        />
        <StatCard
          label="Plan"
          value={me?.subscription.tier ?? "—"}
          hint={
            me
              ? me.subscription.allowed_models.length > 0
                ? `${me.subscription.allowed_models.length} models allowed`
                : "unlimited models"
              : ""
          }
          accent="emerald"
        />
        <StatCard
          label="Open reviews"
          value={0}
          hint="no gates waiting"
          accent="amber"
        />
      </div>

      <section className="overflow-hidden rounded-xl border border-hairline bg-surface shadow-glass">
        <div className="flex items-center justify-between border-b border-hairline px-5 py-3">
          <div className="text-[13px] font-medium text-ink">Recent apps</div>
          <Link
            href="/apps"
            className="text-[11px] text-ink-dim hover:text-ink"
          >
            View all →
          </Link>
        </div>
        <div className="divide-y divide-hairline">
          {!apps || apps.length === 0 ? (
            <div className="flex items-center justify-center px-5 py-12 text-sm text-ink-dim">
              No apps yet —{" "}
              <Link
                href="/apps"
                className="ml-1 text-accent hover:text-accent-strong"
              >
                create your first
              </Link>
              .
            </div>
          ) : (
            apps.slice(0, 5).map((app) => (
              <Link
                key={app.id}
                href="/apps"
                className="group flex items-center justify-between px-5 py-3 transition-colors hover:bg-surface-2"
              >
                <div className="flex items-center gap-3">
                  <span className="h-2 w-2 rounded-full bg-accent/70 group-hover:bg-accent" />
                  <div>
                    <div className="text-sm font-medium text-ink">
                      {app.name}
                    </div>
                    <div className="font-mono text-[10px] text-ink-faint">
                      {app.latest_run_id ?? "not started"}
                    </div>
                  </div>
                </div>
                <StatusPill status={app.status} />
              </Link>
            ))
          )}
        </div>
      </section>
    </div>
  );
}

function StatCard({
  label,
  value,
  hint,
  accent,
}: {
  label: string;
  value: string | number;
  hint: string;
  accent: "violet" | "emerald" | "amber";
}) {
  const ring = {
    violet: "from-accent/40",
    emerald: "from-ok/40",
    amber: "from-warn/40",
  }[accent];
  return (
    <div className="relative overflow-hidden rounded-xl border border-hairline bg-surface p-4 shadow-glass">
      <div
        className={`pointer-events-none absolute -right-12 -top-12 h-32 w-32 rounded-full bg-gradient-to-br ${ring} to-transparent blur-2xl`}
      />
      <div className="relative">
        <div className="text-[10px] font-medium uppercase tracking-wider text-ink-faint">
          {label}
        </div>
        <div className="mt-1 text-2xl font-semibold tracking-tight text-ink">
          {value}
        </div>
        <div className="mt-1 text-[11px] text-ink-dim">{hint}</div>
      </div>
    </div>
  );
}

function StatusPill({ status }: { status: string }) {
  const colour =
    status === "running"
      ? "border-accent/40 text-accent"
      : status === "failed"
        ? "border-danger/40 text-danger"
        : status === "succeeded"
          ? "border-ok/40 text-ok"
          : "border-hairline text-ink-dim";
  return (
    <span
      className={`rounded-full border px-2 py-0.5 text-[10px] uppercase tracking-wider ${colour}`}
    >
      {status}
    </span>
  );
}
