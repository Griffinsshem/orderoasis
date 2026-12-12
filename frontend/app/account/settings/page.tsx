"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { Footer } from "@/components/layout/footer";
import { get, post } from "@/lib/api";
import { getErrorMessage } from "@/lib/utils";
import type { User } from "@/lib/types";
import { useAuth } from "@/store/auth";

const pwSchema = z.object({
  current_password: z.string().min(1, "Current password required"),
  new_password: z.string().min(8, "Minimum 8 characters")
    .regex(/[A-Z]/, "Need at least one uppercase letter")
    .regex(/[0-9]/, "Need at least one number"),
  new_password_confirm: z.string(),
}).refine(d => d.new_password === d.new_password_confirm, {
  message: "Passwords don't match",
  path: ["new_password_confirm"],
});
type PwForm = z.infer<typeof pwSchema>;

const input =
  "w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors";

function PasswordCard() {
  const [busy, setBusy] = useState(false);
  const { register, handleSubmit, reset, formState: { errors } } = useForm<PwForm>({
    resolver: zodResolver(pwSchema),
  });

  const onSubmit = async (data: PwForm) => {
    setBusy(true);
    try {
      await post("/auth/password/change", data);
      toast.success("Password changed");
      reset();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="card-glass p-6 space-y-4">
      <h2 className="font-display font-semibold text-xl">Password</h2>
      <div>
        <label htmlFor="current_password" className="block text-xs text-white/50 mb-1.5 font-medium">Current password</label>
        <input id="current_password" type="password" autoComplete="current-password" {...register("current_password")} className={input} />
        {errors.current_password && <p className="text-red-400 text-xs mt-1">{errors.current_password.message}</p>}
      </div>
      <div>
        <label htmlFor="new_password" className="block text-xs text-white/50 mb-1.5 font-medium">New password</label>
        <input id="new_password" type="password" autoComplete="new-password" {...register("new_password")} className={input} />
        {errors.new_password && <p className="text-red-400 text-xs mt-1">{errors.new_password.message}</p>}
      </div>
      <div>
        <label htmlFor="new_password_confirm" className="block text-xs text-white/50 mb-1.5 font-medium">Confirm new password</label>
        <input id="new_password_confirm" type="password" autoComplete="new-password" {...register("new_password_confirm")} className={input} />
        {errors.new_password_confirm && <p className="text-red-400 text-xs mt-1">{errors.new_password_confirm.message}</p>}
      </div>
      <button type="submit" disabled={busy} className="btn-gold disabled:opacity-50">
        {busy ? "Updating…" : "Change password"}
      </button>
    </form>
  );
}

function TwoFactorCard() {
  const user    = useAuth(s => s.user);
  const setUser = useAuth(s => s.setUser);
  const [secret, setSecret] = useState<string | null>(null);
  const [uri, setUri]       = useState<string | null>(null);
  const [code, setCode]     = useState("");
  const [busy, setBusy]     = useState(false);

  const enabled = user?.totp_enabled === true;

  async function start() {
    setBusy(true);
    try {
      const res = await post<{ otpauth_uri: string }>("/auth/2fa/setup");
      setUri(res.otpauth_uri);
      try {
        setSecret(new URL(res.otpauth_uri).searchParams.get("secret"));
      } catch {
        setSecret(null);
      }
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    setBusy(true);
    try {
      await post("/auth/2fa/enable", { code: code.trim() });
      setUser(await get<User>("/auth/me"));
      setUri(null);
      setSecret(null);
      setCode("");
      toast.success("Two-factor authentication enabled");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card-glass p-6 space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="font-display font-semibold text-xl">Two-factor authentication</h2>
          <p className="text-white/40 text-sm mt-1">
            Require a code from an authenticator app (Google Authenticator, Authy, 1Password…) when you sign in.
          </p>
        </div>
        <span className={`text-xs px-2.5 py-1 rounded-full whitespace-nowrap ${enabled ? "bg-emerald-500/10 text-emerald-400" : "bg-white/5 text-white/40"}`}>
          {enabled ? "Enabled" : "Off"}
        </span>
      </div>

      {!enabled && !uri && (
        <button onClick={start} disabled={busy} className="btn-ghost disabled:opacity-50">
          {busy ? "Preparing…" : "Set up two-factor"}
        </button>
      )}

      {!enabled && uri && (
        <div className="space-y-4">
          <p className="text-white/60 text-sm">
            In your authenticator app, add a new account using this key, then enter the 6-digit code it shows.
          </p>
          <div className="bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 font-mono text-sm break-all select-all">
            {secret ?? uri}
          </div>
          <div className="flex gap-3">
            <input
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              inputMode="numeric"
              placeholder="000000"
              aria-label="6-digit code"
              className={`${input} tracking-widest max-w-[10rem]`}
            />
            <button onClick={confirm} disabled={busy || code.length !== 6} className="btn-gold disabled:opacity-50">
              {busy ? "Verifying…" : "Enable"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AccountSettingsPage() {
  const router = useRouter();
  const isAuth = useAuth(s => s.user !== null);
  const hydrated = useAuth(s => s.hasHydrated);

  useEffect(() => {
    // Wait until the saved login state has loaded; before that, isAuth is always false.
    if (hydrated && !isAuth) router.push("/auth/login");
  }, [hydrated, isAuth, router]);

  return (
    <>
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        <div className="max-w-2xl mx-auto px-6 space-y-6">
          <h1 className="font-display font-bold text-3xl mb-2">Account settings</h1>
          {isAuth && (
            <>
              <PasswordCard />
              <TwoFactorCard />
            </>
          )}
          <p className="text-white/40 text-sm">
            Update your name and phone number on your{" "}
            <Link href="/profile" className="text-gold-400 hover:text-gold-300 transition-colors">profile</Link>.
          </p>
        </div>
      </main>
      <Footer />
    </>
  );
}
