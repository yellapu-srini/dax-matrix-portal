"use client";

import { useState } from "react";

import { api } from "@/lib/api";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">(
    "idle",
  );
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setState("sending");
    setError(null);
    try {
      await api.requestMagicLink(email);
      setState("sent");
    } catch (err) {
      setState("error");
      setError(err instanceof Error ? err.message : "Unknown error");
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-canvas px-4">
      <div className="pointer-events-none absolute inset-0 canvas-grid" />
      <div className="pointer-events-none absolute left-1/2 top-0 h-[420px] w-[680px] -translate-x-1/2 rounded-full bg-accent/20 blur-[120px]" />

      <div className="relative w-full max-w-sm rounded-2xl border border-hairline bg-surface p-8 shadow-glass">
        <div className="mb-6 flex items-center gap-2">
          <span className="relative inline-block h-7 w-7 overflow-hidden rounded-md bg-gradient-to-br from-accent via-accent-strong to-fuchsia-500 shadow-[0_0_24px_-4px_rgba(167,139,250,0.6)]">
            <span className="absolute inset-[3px] rounded-[4px] bg-canvas/40" />
          </span>
          <div className="flex flex-col">
            <span className="text-sm font-semibold tracking-tight text-ink">
              MATRIX
            </span>
            <span className="text-[10px] text-ink-faint">
              powered by DAX Studio
            </span>
          </div>
        </div>

        {state === "sent" ? (
          <div className="space-y-2">
            <h2 className="text-lg font-semibold text-ink">Check your inbox</h2>
            <p className="text-sm text-ink-dim">
              We sent a sign-in link to{" "}
              <span className="text-ink">{email}</span>. It expires in 15
              minutes.
            </p>
            <button
              type="button"
              onClick={() => setState("idle")}
              className="mt-4 text-xs text-ink-faint hover:text-ink-dim"
            >
              Use a different email
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <h2 className="text-lg font-semibold text-ink">Sign in</h2>
              <p className="mt-1 text-sm text-ink-dim">
                We&apos;ll email you a secure link — no password required.
              </p>
            </div>
            <label className="block text-[10px] font-medium uppercase tracking-wider text-ink-faint">
              Work email
              <input
                type="email"
                required
                autoFocus
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@company.com"
                className="mt-1 w-full rounded-md border border-hairline bg-surface-2 px-3 py-2 text-sm normal-case tracking-normal text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
              />
            </label>
            <button
              type="submit"
              disabled={state === "sending" || !email}
              className="w-full rounded-md bg-accent px-3 py-2 text-sm font-medium text-canvas transition-colors hover:bg-accent-strong disabled:cursor-not-allowed disabled:opacity-50"
            >
              {state === "sending" ? "Sending…" : "Send magic link"}
            </button>
            {state === "error" && error && (
              <p className="text-xs text-danger">{error}</p>
            )}
          </form>
        )}
      </div>
    </div>
  );
}
