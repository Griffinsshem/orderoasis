export default function Loading() {
  return (
    <div
      className="flex min-h-[60vh] flex-col items-center justify-center gap-4"
      role="status"
      aria-live="polite"
    >
      <div className="h-10 w-10 animate-spin rounded-full border-2 border-white/10 border-t-amber-400" />
      <p className="text-sm text-white/50">Loading…</p>
    </div>
  );
}
