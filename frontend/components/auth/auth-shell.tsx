import Link from "next/link";

export const authInput =
  "w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors";

/** Page frame shared by the account-recovery pages: logo, heading and a card. */
export function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  return (
    <main className="min-h-screen bg-obsidian-950 flex items-center justify-center px-6 py-16 relative overflow-hidden">
      <div
        className="absolute inset-0 pointer-events-none"
        style={{ background: "radial-gradient(ellipse 50% 60% at 50% 40%, rgba(245,158,11,0.07) 0%, transparent 70%)" }}
      />
      <div className="w-full max-w-sm relative">
        <div className="text-center mb-8">
          <Link href="/" className="inline-flex items-center gap-2 justify-center mb-6">
            <div className="w-10 h-10 rounded-xl glass-gold flex items-center justify-center">
              <span className="font-display font-black text-gold-400 text-lg">O</span>
            </div>
            <span className="font-display font-bold text-xl">
              Order<span className="text-gradient-gold">Oasis</span>
            </span>
          </Link>
          <h1 className="font-display font-bold text-2xl mb-1">{title}</h1>
          {subtitle && <p className="text-white/40 text-sm">{subtitle}</p>}
        </div>
        <div className="card-glass p-6 space-y-4">{children}</div>
      </div>
    </main>
  );
}
