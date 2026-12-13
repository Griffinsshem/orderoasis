"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, Mail, Lock, User } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { post } from "@/lib/api";
import { getErrorMessage } from "@/lib/utils";
import toast from "react-hot-toast";
import { passwordSchema, PASSWORD_HINT } from "@/lib/password";
import { ResendVerification } from "@/components/auth/resend-verification";
import { AuthShell } from "@/components/auth/auth-shell";

const schema = z.object({
  first_name: z.string().trim().min(1, "First name required").max(50),
  last_name:  z.string().trim().min(1, "Last name required").max(50),
  email:     z.string().email("Invalid email"),
  password:  passwordSchema,
  confirm:   z.string(),
}).refine(d => d.password === d.confirm, {
  message: "Passwords don't match",
  path: ["confirm"],
});

type FormData = z.infer<typeof schema>;

export default function RegisterPage() {
  const router = useRouter();
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);

  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (data: FormData) => {
    setLoading(true);
    try {
      const result = await post<{ email_verification_required?: boolean }>("/auth/register", {
        first_name:       data.first_name,
        last_name:        data.last_name,
        email:            data.email,
        password:         data.password,
        password_confirm: data.confirm,
      });
      if (result?.email_verification_required === false) {
        // Demo mode: no email step, so go straight to sign in with the new account.
        toast.success("Account created! You can sign in now.");
        router.push(`/auth/login?email=${encodeURIComponent(data.email)}`);
        return;
      }
      setSentTo(data.email);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err) || "Registration failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  if (sentTo) {
    return (
      <AuthShell title="Check your email" subtitle="One last step to activate your account">
        <p className="text-sm text-white/70">
          We sent a verification link to <span className="text-white">{sentTo}</span>. Open it to
          activate your account, then sign in. The link works for 24 hours.
        </p>
        <p className="text-xs text-white/40">Nothing arrived? Check your spam folder first.</p>
        <ResendVerification email={sentTo} />
        <Link href="/auth/login" className="btn-gold w-full block text-center">Go to sign in</Link>
      </AuthShell>
    );
  }

  return (
    <main className="min-h-screen bg-obsidian-950 flex items-center justify-center px-6 py-16 relative overflow-hidden">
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
          <h1 className="font-display font-bold text-2xl mb-1">Create account</h1>
          <p className="text-white/40 text-sm">Join Nairobi&rsquo;s finest food platform</p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="card-glass p-6 space-y-4">
          {/* Name */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-white/50 mb-1.5 font-medium">First Name</label>
              <div className="relative">
                <User size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
                <input
                  {...register("first_name")}
                  type="text"
                  autoComplete="given-name"
                  placeholder="Jane"
                  className="w-full bg-white/5 border border-white/10 rounded-lg pl-9 pr-3 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
                />
              </div>
              {errors.first_name && <p className="text-red-400 text-xs mt-1">{errors.first_name.message}</p>}
            </div>
            <div>
              <label className="block text-xs text-white/50 mb-1.5 font-medium">Last Name</label>
              <input
                {...register("last_name")}
                type="text"
                autoComplete="family-name"
                placeholder="Doe"
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
              />
              {errors.last_name && <p className="text-red-400 text-xs mt-1">{errors.last_name.message}</p>}
            </div>
          </div>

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
            <label className="block text-xs text-white/50 mb-1.5 font-medium">Password</label>
            <div className="relative">
              <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
              <input
                {...register("password")}
                type={showPwd ? "text" : "password"}
                autoComplete="new-password"
                placeholder="12+ characters"
                aria-describedby="password-hint"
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
            <p id="password-hint" className="text-white/30 text-xs mt-1">{PASSWORD_HINT}</p>
            {errors.password && <p className="text-red-400 text-xs mt-1">{errors.password.message}</p>}
          </div>

          {/* Confirm */}
          <div>
            <label className="block text-xs text-white/50 mb-1.5 font-medium">Confirm Password</label>
            <div className="relative">
              <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
              <input
                {...register("confirm")}
                type={showPwd ? "text" : "password"}
                autoComplete="new-password"
                placeholder="Repeat your password"
                className="w-full bg-white/5 border border-white/10 rounded-lg pl-9 pr-4 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
              />
            </div>
            {errors.confirm && <p className="text-red-400 text-xs mt-1">{errors.confirm.message}</p>}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="btn-gold w-full mt-2 disabled:opacity-50"
          >
            {loading ? "Creating account…" : "Create Account"}
          </button>

          <p className="text-center text-white/30 text-xs pt-1">
            Already have an account?{" "}
            <Link href="/auth/login" className="text-gold-400 hover:text-gold-300 transition-colors">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </main>
  );
}
