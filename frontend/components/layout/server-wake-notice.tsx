"use client";

import { useServerStatus } from "@/lib/server-status";

export function ServerWakeNotice() {
  const waking = useServerStatus((s) => s.waking);
  if (!waking) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed inset-x-4 bottom-6 z-[60] mx-auto flex max-w-md items-center gap-3 rounded-2xl border border-amber-400/30 bg-obsidian-950/95 px-5 py-4 shadow-xl backdrop-blur"
    >
      <div className="h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-white/10 border-t-amber-400" />
      <p className="text-sm text-white/80">
        Waking up the kitchen. The first load after a quiet spell can take up to a minute.
      </p>
    </div>
  );
}
