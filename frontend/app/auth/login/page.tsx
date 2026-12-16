"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Eye, EyeOff, Mail, Lock, ShieldCheck } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { get, post } from "@/lib/api";
import type { AuthResponse, User } from "@/lib/types";
import { getErrorCode, getErrorMessage, userFirstName } from "@/lib/utils";
import { ResendVerification } from "@/components/auth/resend-verification";
import { DemoLogin } from "@/components/auth/demo-login";
import { useAuth } from "@/store/auth";
import toast from "react-hot-toast";
import { safeNextPath } from "@/lib/route-guard";

const schema = z.object({
  email:    z.string().email("Invalid email"),
  password: z.string().min(1, "Password required"),
  totp_code: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export default function LoginPage() {
  const setUser      = useAuth(s => s.setUser);
  const [showPwd, setShowPwd]     = useState(false);
  const [needs2FA, setNeeds2FA]   = useState(false);
  const [loading, setLoading]     = useState(false);
  const [unverifiedEmail, setUnverifiedEmail] = useState<string | null>(null);

  const { register, handleSubmit, setValue, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  // After sign-up the register page sends people here with their address filled in.
  useEffect(() => {
    const email = new URLSearchParams(window.location.search).get("email");
    if (email && /^\S+@\S+\.\S+$/.test(email)) setValue("email", email);
  }, [setValue]);

  const onSubmit = async (data: FormData) => {
    setLoading(true);
    setUnverifiedEmail(null);
    try {
      if (needs2FA) {
        await post("/auth/2fa/verify", { code: (data.totp_code ?? "").trim() });
      } else {
        const res = await post<AuthResponse>("/auth/login", {
          email: data.email,
          password: data.password,
        });
        if (res.requires_2fa) {
          setNeeds2FA(true);
          toast("Enter your 2-factor code", { icon: "🔐" });
          return;
        }
      }
      const user = await get<User>("/auth/me");
      setUser(user);
      toast.success(`Welcome back, ${userFirstName(user)}!`);
      // Return to the page the visitor was trying to reach, if any. A full page
      // load (not router.push) is deliberate: while logged out, Next.js prefetched
      // links like "My Orders" and cached the middleware's redirect to /auth/login.
      // A client-side push would reuse that stale redirect and bounce back here.
      const next = safeNextPath(new URLSearchParams(window.location.search).get("next"));
      window.location.assign(next ?? "/restaurants");
    } catch (err: unknown) {
      if (getErrorCode(err) === "email_not_verified") {
        setUnverifiedEmail(data.email);
        return;
      }
      toast.error(getErrorMessage(err) || "Invalid credentials");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-obsidian-950 flex items-center justify-center px-6 relative overflow-hidden">
      {/* BG bloom */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{ background: "radial-gradient(ellipse 50% 60% at 50% 40%, rgba(245,158,11,0.07) 0%, transparent 70%)" }}
      />

      <div
        className="w-full max-w-sm"
      >
        {/* Logo */}
        <div className="text-center mb-8">
          <Link href="/" className="inline-flex items-center gap-2 justify-center mb-6">
            <div className="w-10 h-10 rounded-xl glass-gold flex items-center justify-center">
              <span className="font-display font-black text-gold-400 text-lg">O</span>
            </div>
            <span className="font-display font-bold text-xl">
              Order<span className="text-gradient-gold">Oasis</span>
            </span>
          </Link>
          <h1 className="font-display font-bold text-2xl mb-1">Welcome back</h1>
          <p className="text-white/40 text-sm">Sign in to your account</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit(onSubmit)} className="card-glass p-6 space-y-4">
          {/* Email */}
          <div>
            <label className="block text-xs text-white/50 mb-1.5 font-medium">Email</label>
            <div className="relative">
              <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
              <input
                {...register("email")}
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                className="w-full bg-white/5 border border-white/10 rounded-lg pl-9 pr-4 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
              />
            </div>
            {errors.email && <p className="text-red-400 text-xs mt-1">{errors.email.message}</p>}
          </div>

          {/* Password */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs text-white/50 font-medium">Password</label>
              {process.env.NEXT_PUBLIC_HIDE_PASSWORD_RESET !== "1" && (
                <Link href="/forgot-password" className="text-xs text-gold-400 hover:text-gold-300 transition-colors">
                  Forgot password?
                </Link>
              )}
            </div>
            <div className="relative">
              <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
              <input
                {...register("password")}
                type={showPwd ? "text" : "password"}
                autoComplete="current-password"
                placeholder="••••••••"
                className="w-full bg-white/5 border border-white/10 rounded-lg pl-9 pr-10 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
              />
              <button
                type="button"
                onClick={() => setShowPwd(v => !v)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-white/30 hover:text-white/70 transition-colors"
              >
                {showPwd ? <EyeOff size={14} /> : <Eye size={14} />}
              </button>
            </div>
            {errors.password && <p className="text-red-400 text-xs mt-1">{errors.password.message}</p>}
          </div>

          {/* 2FA */}
          {needs2FA && (
            <div
            >
              <label className="block text-xs text-white/50 mb-1.5 font-medium">
                2-Factor Code
              </label>
              <div className="relative">
                <ShieldCheck size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gold-400/60" />
                <input
                  {...register("totp_code")}
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  placeholder="000000"
                  className="w-full bg-white/5 border border-gold-500/30 rounded-lg pl-9 pr-4 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/60 transition-colors tracking-widest"
                />
              </div>
            </div>
          )}

          {unverifiedEmail && (
            <div role="alert" className="rounded-lg border border-amber-400/30 bg-amber-400/5 p-3 space-y-2">
              <p className="text-sm text-white/80">
                Your email isn&rsquo;t verified yet. Open the link we emailed to <span className="text-white">{unverifiedEmail}</span>, then sign in.
              </p>
              <ResendVerification email={unverifiedEmail} />
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="btn-gold w-full mt-2 disabled:opacity-50"
          >
            {loading ? "Signing in…" : "Sign In"}
          </button>

          <p className="text-center text-white/30 text-xs pt-1">
            Don&rsquo;t have an account?{" "}
            <Link href="/auth/register" className="text-gold-400 hover:text-gold-300 transition-colors">
              Register
            </Link>
          </p>
        </form>

        <DemoLogin />
      </div>
    </main>
  );
}
