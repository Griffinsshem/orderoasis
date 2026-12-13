"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Eye, EyeOff, Lock } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { get, post } from "@/lib/api";
import { getErrorMessage } from "@/lib/utils";
import { passwordSchema, PASSWORD_HINT } from "@/lib/password";
import { AuthShell, authInput } from "@/components/auth/auth-shell";

const schema = z
  .object({ password: passwordSchema, confirm: z.string() })
  .refine((d) => d.password === d.confirm, { message: "Passwords don't match", path: ["confirm"] });
type FormData = z.infer<typeof schema>;

function ResetPasswordForm() {
  const token = useSearchParams().get("token") ?? "";
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const [linkProblem, setLinkProblem] = useState(false);
  // Ask the server up front whether this link is still usable (links work once).
  const [checking, setChecking] = useState(Boolean(token));
  const checked = useRef(false);

  useEffect(() => {
    if (!token || checked.current) return;
    checked.current = true;
    get("/auth/password/reset-check", { token })
      .catch((err) => {
        const status = (err as { response?: { status?: number } })?.response?.status;
        if (status === 400) setLinkProblem(true);
      })
      .finally(() => setChecking(false));
  }, [token]);
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (data: FormData) => {
    setLoading(true);
    try {
      await post("/auth/password/reset", {
        token,
        new_password: data.password,
        new_password_confirm: data.confirm,
      });
      setDone(true);
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      if (status === 400) setLinkProblem(true);
      else toast.error(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  if (checking) {
    return (
      <AuthShell title="Checking your link" subtitle="One moment…">
        <div className="flex justify-center py-4" role="status" aria-live="polite">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-white/10 border-t-amber-400" />
        </div>
      </AuthShell>
    );
  }

  if (done) {
    return (
      <AuthShell title="Password updated" subtitle="You can now sign in with your new password">
        <Link href="/auth/login" className="btn-gold w-full block text-center">Go to sign in</Link>
      </AuthShell>
    );
  }

  if (!token || linkProblem) {
    return (
      <AuthShell title="This link can't be used" subtitle="It may have expired or already been used">
        <p className="text-sm text-white/70">
          Reset links work once and expire after 1 hour. Request a new one and we will email it right away.
        </p>
        <Link href="/forgot-password" className="btn-gold w-full block text-center">Get a new link</Link>
      </AuthShell>
    );
  }

  return (
    <AuthShell title="Choose a new password" subtitle={PASSWORD_HINT}>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <div>
          <label htmlFor="password" className="block text-xs text-white/50 mb-1.5 font-medium">New password</label>
          <div className="relative">
            <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
            <input
              id="password"
              type={showPwd ? "text" : "password"}
              autoComplete="new-password"
              {...register("password")}
              className={`${authInput} pl-9 pr-10`}
            />
            <button
              type="button"
              onClick={() => setShowPwd((v) => !v)}
              aria-label={showPwd ? "Hide password" : "Show password"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-white/30 hover:text-white/70 transition-colors"
            >
              {showPwd ? <EyeOff size={14} /> : <Eye size={14} />}
            </button>
          </div>
          {errors.password && <p className="text-red-400 text-xs mt-1">{errors.password.message}</p>}
        </div>
        <div>
          <label htmlFor="confirm" className="block text-xs text-white/50 mb-1.5 font-medium">Confirm new password</label>
          <div className="relative">
            <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
            <input
              id="confirm"
              type={showPwd ? "text" : "password"}
              autoComplete="new-password"
              {...register("confirm")}
              className={`${authInput} pl-9`}
            />
          </div>
          {errors.confirm && <p className="text-red-400 text-xs mt-1">{errors.confirm.message}</p>}
        </div>
        <button type="submit" disabled={loading} className="btn-gold w-full disabled:opacity-50">
          {loading ? "Saving…" : "Set new password"}
        </button>
      </form>
    </AuthShell>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={null}>
      <ResetPasswordForm />
    </Suspense>
  );
}
