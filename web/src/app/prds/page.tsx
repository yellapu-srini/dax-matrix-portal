"use client";

import { useMemo, useRef, useState } from "react";

type Prd = {
  id: string;
  title: string;
  filename: string | null;
  source: "pasted" | "uploaded";
  body: string;
  updated_at: string;
};

export default function PrdsPage() {
  const [prds, setPrds] = useState<Prd[]>([]);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    if (!query.trim()) return prds;
    const q = query.toLowerCase();
    return prds.filter(
      (p) =>
        p.title.toLowerCase().includes(q) ||
        p.filename?.toLowerCase().includes(q),
    );
  }, [prds, query]);

  function handleCreate(prd: Prd) {
    setPrds((prev) => [prd, ...prev]);
    setOpen(false);
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight text-ink">
            PRDs
          </h1>
          <p className="mt-1 text-sm text-ink-dim">
            Product requirements documents that drive the 11-agent pipeline.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-canvas transition-colors hover:bg-accent-strong"
        >
          + New PRD
        </button>
      </div>

      <div className="rounded-md border border-hairline bg-surface-2 px-4 py-2 text-[11px] text-ink-dim">
        PRDs are local-only until the `/api/prds` endpoint lands. Anything you
        add here lives in this tab.
      </div>

      <section className="overflow-hidden rounded-xl border border-hairline bg-surface shadow-glass">
        <div className="flex items-center justify-between border-b border-hairline px-5 py-3">
          <h2 className="text-[13px] font-medium text-ink">All PRDs</h2>
          <input
            type="search"
            placeholder="Filter by title or filename"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="h-7 w-64 rounded-md border border-hairline bg-surface-2 px-2 text-xs text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
          />
        </div>

        {filtered.length === 0 ? (
          <div className="px-5 py-12 text-center text-sm text-ink-dim">
            {prds.length === 0 ? (
              <>
                No PRDs yet —{" "}
                <button
                  type="button"
                  onClick={() => setOpen(true)}
                  className="text-accent hover:text-accent-strong"
                >
                  create your first
                </button>
                .
              </>
            ) : (
              "No matches for that filter."
            )}
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-[10px] uppercase tracking-wider text-ink-faint">
                <th className="px-5 py-2 font-medium">Title</th>
                <th className="px-5 py-2 font-medium">Source</th>
                <th className="px-5 py-2 font-medium">Size</th>
                <th className="px-5 py-2 font-medium">Updated</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((p) => (
                <tr
                  key={p.id}
                  className="border-t border-hairline transition-colors hover:bg-surface-2"
                >
                  <td className="px-5 py-3">
                    <div className="font-medium text-ink">{p.title}</div>
                    {p.filename && (
                      <div className="font-mono text-[10px] text-ink-faint">
                        {p.filename}
                      </div>
                    )}
                  </td>
                  <td className="px-5 py-3 text-[11px] text-ink-dim">
                    {p.source}
                  </td>
                  <td className="px-5 py-3 font-mono text-[11px] text-ink-dim">
                    {p.body.length.toLocaleString()} chars
                  </td>
                  <td className="px-5 py-3 text-[11px] text-ink-dim">
                    {new Date(p.updated_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {open && (
        <NewPrdModal onClose={() => setOpen(false)} onCreate={handleCreate} />
      )}
    </div>
  );
}

function NewPrdModal({
  onClose,
  onCreate,
}: {
  onClose: () => void;
  onCreate: (prd: Prd) => void;
}) {
  const [tab, setTab] = useState<"paste" | "upload">("paste");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [filename, setFilename] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  async function handleFile(file: File) {
    if (!file.name.match(/\.(md|markdown|txt)$/i)) {
      setError("Upload a .md or .txt file.");
      return;
    }
    const text = await file.text();
    setBody(text);
    setFilename(file.name);
    if (!title) {
      setTitle(file.name.replace(/\.(md|markdown|txt)$/i, ""));
    }
    setError(null);
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!title.trim() || !body.trim()) {
      setError("Title and body are both required.");
      return;
    }
    onCreate({
      id: crypto.randomUUID(),
      title: title.trim(),
      filename: tab === "upload" ? filename : null,
      source: tab === "upload" ? "uploaded" : "pasted",
      body,
      updated_at: new Date().toISOString(),
    });
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-xl border border-hairline bg-surface shadow-glass"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-hairline px-5 py-3">
          <h2 className="text-[13px] font-medium text-ink">New PRD</h2>
          <button
            type="button"
            onClick={onClose}
            className="text-ink-faint hover:text-ink-dim"
          >
            ✕
          </button>
        </div>

        <div className="flex gap-1 border-b border-hairline px-5 pt-3">
          <TabButton
            active={tab === "paste"}
            onClick={() => setTab("paste")}
            label="Paste markdown"
          />
          <TabButton
            active={tab === "upload"}
            onClick={() => setTab("upload")}
            label="Upload .md"
          />
        </div>

        <form onSubmit={submit} className="space-y-4 px-5 py-4">
          <label className="block">
            <span className="mb-1 block text-[10px] font-medium uppercase tracking-wider text-ink-faint">
              Title
            </span>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Pricing v1"
              className="w-full rounded-md border border-hairline bg-surface-2 px-3 py-2 text-sm text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
              required
            />
          </label>

          {tab === "paste" ? (
            <label className="block">
              <span className="mb-1 block text-[10px] font-medium uppercase tracking-wider text-ink-faint">
                Markdown
              </span>
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="# Goals&#10;&#10;Describe the product requirements…"
                className="min-h-[200px] w-full rounded-md border border-hairline bg-surface-2 px-3 py-2 font-mono text-[12px] leading-5 text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
                required
              />
            </label>
          ) : (
            <div>
              <span className="mb-1 block text-[10px] font-medium uppercase tracking-wider text-ink-faint">
                File
              </span>
              <input
                ref={fileInput}
                type="file"
                accept=".md,.markdown,.txt"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void handleFile(file);
                }}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInput.current?.click()}
                className="flex w-full items-center justify-center rounded-md border border-dashed border-hairline bg-surface-2 px-4 py-8 text-sm text-ink-dim transition-colors hover:border-accent hover:text-ink"
              >
                {filename ? (
                  <span className="font-mono text-[12px] text-ink">
                    {filename} · {body.length.toLocaleString()} chars
                  </span>
                ) : (
                  <span>Click to choose a .md or .txt file</span>
                )}
              </button>
            </div>
          )}

          {error && <p className="text-xs text-danger">{error}</p>}

          <div className="flex items-center justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-hairline px-3 py-1.5 text-xs text-ink-dim hover:border-hairline-strong hover:text-ink"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-canvas transition-colors hover:bg-accent-strong"
            >
              Save PRD
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function TabButton({
  active,
  onClick,
  label,
}: {
  active: boolean;
  onClick: () => void;
  label: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={
        "relative px-3 pb-2 pt-1 text-xs transition-colors " +
        (active
          ? "font-medium text-ink"
          : "text-ink-dim hover:text-ink")
      }
    >
      {label}
      {active && (
        <span className="absolute inset-x-2 -bottom-px h-[2px] rounded-full bg-accent" />
      )}
    </button>
  );
}
