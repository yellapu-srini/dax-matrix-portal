export function ComingSoon({
  title,
  blurb,
}: {
  title: string;
  blurb: string;
}) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-ink">
          {title}
        </h1>
        <p className="mt-1 text-sm text-ink-dim">{blurb}</p>
      </div>
      <div className="flex items-center justify-center rounded-xl border border-dashed border-hairline bg-surface px-6 py-16 text-center shadow-glass">
        <div>
          <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-surface-2 text-ink-dim">
            ◷
          </div>
          <div className="text-sm font-medium text-ink">Coming soon</div>
          <p className="mt-1 text-xs text-ink-faint">
            This page is on the v1 roadmap.
          </p>
        </div>
      </div>
    </div>
  );
}
