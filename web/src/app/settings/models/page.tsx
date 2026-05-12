"use client";

import { useMutation, useQueries, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { AGENTS, api } from "@/lib/api";

export default function ModelSettingsPage() {
  const qc = useQueryClient();
  const [available, prefs] = useQueries({
    queries: [
      { queryKey: ["models", "available"], queryFn: api.availableModels },
      { queryKey: ["models", "prefs"], queryFn: api.getPrefs },
    ],
  });

  const [draft, setDraft] = useState<Record<string, string>>({});

  useEffect(() => {
    if (prefs.data) {
      setDraft(prefs.data.prefs);
    }
  }, [prefs.data]);

  const savePrefs = useMutation({
    mutationFn: api.putPrefs,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["models", "prefs"] });
    },
  });

  const availableModels = available.data?.models ?? [];
  const loading = available.isLoading || prefs.isLoading;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-ink">
          Model preferences
        </h1>
        <p className="mt-1 text-sm text-ink-dim">
          Pick the model each agent uses. Agents you don&apos;t override inherit
          the platform default — Haiku for triage, Sonnet for generation, Opus
          for the Architect.
        </p>
      </div>

      <section className="rounded-xl border border-hairline bg-surface shadow-glass">
        <div className="border-b border-hairline px-5 py-3 text-[13px] font-medium text-ink">
          Per-agent routing
        </div>
        {loading ? (
          <p className="px-5 py-8 text-sm text-ink-dim">Loading…</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-[10px] uppercase tracking-wider text-ink-faint">
                <th className="px-5 py-2 font-medium">Agent</th>
                <th className="px-5 py-2 font-medium">Model</th>
              </tr>
            </thead>
            <tbody>
              {AGENTS.map((agent) => (
                <tr
                  key={agent}
                  className="border-t border-hairline transition-colors hover:bg-surface-2"
                >
                  <td className="px-5 py-2 font-mono text-[12px] text-ink-dim">
                    {agent}
                  </td>
                  <td className="px-5 py-2">
                    <select
                      className="rounded-md border border-hairline bg-surface-2 px-2 py-1 text-[12px] text-ink focus:border-accent focus:outline-none"
                      value={draft[agent] ?? ""}
                      onChange={(e) => {
                        const next = { ...draft };
                        if (e.target.value === "") {
                          delete next[agent];
                        } else {
                          next[agent] = e.target.value;
                        }
                        setDraft(next);
                      }}
                    >
                      <option value="">— platform default —</option>
                      {availableModels.map((m) => (
                        <option key={m} value={m}>
                          {m}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div className="flex items-center gap-3 border-t border-hairline px-5 py-3">
          <button
            type="button"
            onClick={() => savePrefs.mutate(draft)}
            disabled={savePrefs.isPending}
            className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-canvas hover:bg-accent-strong disabled:opacity-50"
          >
            {savePrefs.isPending ? "Saving…" : "Save preferences"}
          </button>
          {savePrefs.isError && (
            <p className="text-xs text-danger">
              {(savePrefs.error as Error).message}
            </p>
          )}
          {savePrefs.isSuccess && (
            <p className="text-xs text-ok">Saved.</p>
          )}
        </div>
      </section>
    </div>
  );
}
