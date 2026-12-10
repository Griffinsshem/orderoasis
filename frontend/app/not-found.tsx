import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto flex min-h-[70vh] max-w-lg flex-col items-center justify-center px-6 text-center">
      <div className="card-glass w-full p-10">
        <p className="font-mono text-sm text-amber-400">404</p>
        <h1 className="mt-3 font-display text-3xl font-semibold text-white">
          We couldn&apos;t find that page
        </h1>
        <p className="mt-3 text-sm text-white/60">
          The link may be out of date, or the page may have moved.
        </p>
        <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:justify-center">
          <Link href="/restaurants" className="btn-gold">
            Browse restaurants
          </Link>
          <Link href="/" className="rounded-xl border border-white/10 px-5 py-2.5 text-sm text-white/80 hover:bg-white/5">
            Back to home
          </Link>
        </div>
      </div>
    </div>
  );
}
