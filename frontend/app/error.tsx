"use client";

import { useEffect } from "react";
import Link from "next/link";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Replace with an error tracker (e.g. Sentry) when one is added.
    console.error(error);
  }, [error]);

  return (
    <div className="mx-auto flex min-h-[70vh] max-w-lg flex-col items-center justify-center px-6 text-center">
      <div className="card-glass w-full p-10">
        <p className="font-mono text-sm text-amber-400">Something went wrong</p>
        <h1 className="mt-3 font-display text-3xl font-semibold text-white">
          We couldn&apos;t load this page
        </h1>
        <p className="mt-3 text-sm text-white/60">
          This is on our side, not yours. Please try again in a moment.
        </p>
        {error.digest && (
          <p className="mt-3 font-mono text-xs text-white/30">Reference: {error.digest}</p>
        )}
        <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:justify-center">
          <button type="button" onClick={reset} className="btn-gold">
            Try again
          </button>
          <Link href="/" className="rounded-xl border border-white/10 px-5 py-2.5 text-sm text-white/80 hover:bg-white/5">
            Back to home
          </Link>
        </div>
      </div>
    </div>
  );
}
