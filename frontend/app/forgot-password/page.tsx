"use client";

import { useState } from "react";
import Link from "next/link";
import { Mail } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { post } from "@/lib/api";
import { getErrorMessage } from "@/lib/utils";
import { AuthShell, authInput } from "@/components/auth/auth-shell";

const schema = z.object({ email: z.string().trim().email("Enter a valid email address") });
type FormData = z.infer<typeof schema>;

export default function ForgotPasswordPage() {
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async ({ email }: FormData) => {
    setLoading(true);
    try {
      await post("/auth/password/reset-request", { email });
      setSentTo(email);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  if (sentTo) {
    return (
      <AuthShell title="Check your email" subtitle="Your reset link is on its way">
        <p className="text-sm text-white/70">
          If an account exists for <span className="text-white">{sentTo}</span>, we have sent a link to
          reset the password. It works once and expires in 1 hour.
        </p>
        <p className="text-xs text-white/40">
          Nothing arrived? Check your spam folder, or{" "}
          <button type="button" onClick={() => setSentTo(null)} className="text-gold-400 hover:text-gold-300 underline underline-offset-4">
            try a different address
          </button>
          .
        </p>
        <Link href="/auth/login" className="btn-gold w-full block text-center">Back to sign in</Link>
      </AuthShell>
    );
  }

  return (
    <AuthShell title="Forgot your password?" subtitle="Enter your email and we will send a reset link">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <div>
          <label htmlFor="email" className="block text-xs text-white/50 mb-1.5 font-medium">Email</label>
          <div className="relative">
            <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
            <input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              {...register("email")}
              className={`${authInput} pl-9`}
            />
          </div>
          {errors.email && <p className="text-red-400 text-xs mt-1">{errors.email.message}</p>}
        </div>
        <button type="submit" disabled={loading} className="btn-gold w-full disabled:opacity-50">
          {loading ? "Sending…" : "Send reset link"}
        </button>
        <p className="text-center text-white/30 text-xs">
          Remembered it?{" "}
          <Link href="/auth/login" className="text-gold-400 hover:text-gold-300 transition-colors">Sign in</Link>
        </p>
      </form>
    </AuthShell>
  );
}
