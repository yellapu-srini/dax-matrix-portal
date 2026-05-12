"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api, type AppSummary } from "@/lib/api";

export default function AppsPage() {
  const qc = useQueryClient();
  const apps = useQuery({ queryKey: ["apps"], queryFn: api.listApps });

  const [name, setName] = useState("");
  const [prdTitle, setPrdTitle] = useState("");
  const [prdMarkdown, setPrdMarkdown] = useState("");

  const createApp = useMutation({
    mutationFn: api.createApp,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["apps"] });
      setName("");
      setPrdTitle("");
      setPrdMarkdown("");
    },
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-ink">Apps</h1>
        <p className="mt-1 text-sm text-ink-dim">
          Every app is a PRD driven end-to-end through the 11-agent pipeline.
        </p>
      </div>

      <section className="rounded-xl border border-hairline bg-surface p-6 shadow-glass">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-[13px] font-medium text-ink">New app</h2>
          <span className="font-mono text-[10px] text-ink-faint">
            POST /api/apps
          </span>
        </div>
        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            createApp.mutate({
              name,
              prd_title: prdTitle,
              prd_markdown: prdMarkdown,
            });
          }}
        >
          <Field label="Name">
            <input
              className="field"
              placeholder="pricing"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </Field>
          <Field label="PRD title">
            <input
              className="field"
              placeholder="Pricing v1"
              value={prdTitle}
              onChange={(e) => setPrdTitle(e.target.value)}
              required
            />
          </Field>
          <Field label="PRD markdown">
            <textarea
              className="field min-h-[180px] font-mono text-[12px] leading-5"
              placeholder="# Goals&#10;&#10;Describe the product requirements…"
              value={prdMarkdown}
              onChange={(e) => setPrdMarkdown(e.target.value)}
              required
            />
          </Field>
          <div className="flex items-center gap-3 pt-1">
            <button
              type="submit"
              disabled={createApp.isPending}
              className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-canvas transition-colors hover:bg-accent-strong disabled:opacity-50"
            >
              {createApp.isPending ? "Starting…" : "Start pipeline"}
            </button>
            {createApp.isError && (
              <p className="text-xs text-danger">
                {(createApp.error as Error).message}
              </p>
            )}
          </div>
        </form>
        <style jsx>{`
          .field {
            width: 100%;
            background: var(--bg-elev-2);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 8px 10px;
            font-size: 13px;
            border-radius: 6px;
            outline: none;
            transition: border-color 120ms;
          }
          .field:focus {
            border-color: var(--accent);
          }
          .field::placeholder {
            color: var(--text-faint);
          }
        `}</style>
      </section>

      <section className="overflow-hidden rounded-xl border border-hairline bg-surface shadow-glass">
        <div className="flex items-center justify-between border-b border-hairline px-5 py-3">
          <h2 className="text-[13px] font-medium text-ink">Your apps</h2>
          <span className="text-[11px] text-ink-faint">
            {apps.data?.length ?? 0} total
          </span>
        </div>
        {apps.isLoading && (
          <p className="px-5 py-8 text-sm text-ink-dim">Loading…</p>
        )}
        {apps.isError && (
          <p className="px-5 py-8 text-sm text-danger">
            {(apps.error as Error).message}
          </p>
        )}
        {apps.data?.length === 0 && (
          <p className="px-5 py-12 text-center text-sm text-ink-dim">
            No apps yet — start one above.
          </p>
        )}
        {apps.data && apps.data.length > 0 && (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-[10px] uppercase tracking-wider text-ink-faint">
                <th className="px-5 py-2 font-medium">Name</th>
                <th className="px-5 py-2 font-medium">Status</th>
                <th className="px-5 py-2 font-medium">Latest run</th>
                <th className="px-5 py-2 font-medium">Created</th>
              </tr>
            </thead>
            <tbody>
              {apps.data.map((a: AppSummary) => (
                <tr
                  key={a.id}
                  className="border-t border-hairline transition-colors hover:bg-surface-2"
                >
                  <td className="px-5 py-3 font-medium text-ink">{a.name}</td>
                  <td className="px-5 py-3">
                    <Pill status={a.status} />
                  </td>
                  <td className="px-5 py-3 font-mono text-[11px] text-ink-dim">
                    {a.latest_run_id ?? "—"}
                  </td>
                  <td className="px-5 py-3 text-[11px] text-ink-dim">
                    {new Date(a.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}

function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[10px] font-medium uppercase tracking-wider text-ink-faint">
        {label}
      </span>
      {children}
    </label>
  );
}

function Pill({ status }: { status: string }) {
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
